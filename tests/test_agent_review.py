import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("agent_review", Path(__file__).resolve().parents[1] / "scripts/agent-review.py")
ar = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ar)


class AgentReviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "scope.json"
        self.target = {"head": "abc", "digest": "123", "critic_id": "scope"}

    def capture(self, code="print('observed')"):
        return ar.capture(self.path, self.target, "reviewer", [sys.executable, "-c", code])

    def test_capture_requires_reviewer_decision_and_never_overwrites(self):
        self.capture()
        record = json.loads(self.path.read_text())
        self.assertEqual(record["probe"]["stdout"], "observed\n")
        self.assertIsNone(record["review"]["score"])
        with self.assertRaises(ValueError):
            ar.read_review(self.path, self.target)
        with self.assertRaises(FileExistsError):
            self.capture()

    def test_rejects_negative_or_mismatched_submissions(self):
        self.capture()
        record = json.loads(self.path.read_text())
        review = record["review"]
        review.update(score=9, verdict="pass", blocking_findings=[], independent=True)
        for key in review:
            if review[key] is None:
                review[key] = "fixture"
        self.path.write_text(json.dumps(record))
        ar.read_review(self.path, self.target)
        for field in self.target:
            with self.assertRaises(ValueError):
                ar.read_review(self.path, dict(self.target, **{field: "changed"}))
        for change in (dict(score=8), dict(verdict="veto"), dict(independent=False),
                       dict(blocking_findings=["unresolved"])):
            self.path.write_text(json.dumps(dict(record, review=dict(review, **change))))
            with self.assertRaises(ValueError):
                ar.read_review(self.path, self.target)
        record["probe"]["stdout"] = "edited"
        self.path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            ar.read_review(self.path, self.target)

    def test_failed_probe_keeps_diagnostics(self):
        self.assertEqual(self.capture("import sys; print('bad',file=sys.stderr); sys.exit(4)"), 4)
        self.assertEqual(json.loads(self.path.read_text())["probe"]["stderr"], "bad\n")
        with self.assertRaises(ValueError):
            ar.read_review(self.path, self.target)

    def test_partial_output_rolled_back_on_collision(self):
        self.path.write_text("existing")
        new = self.path.with_name("new")
        with self.assertRaises(FileExistsError):
            ar.emit({new: "test", self.path: "overwrite"})
        self.assertEqual(self.path.read_text(), "existing")
        self.assertFalse(new.exists())

    def test_duplicate_veto_rejected_even_when_nested(self):
        self.path.write_text('{"review":{"verdict":"veto","verdict":"pass"}}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            ar.read_review(self.path, self.target)

    def test_rollback_preserves_other_writer(self):
        for replacement in (False, True):
            def concurrent_edit():
                if replacement:
                    self.path.rename(self.path.with_suffix(".bak"))
                self.path.write_text("other writer")
                raise ValueError("invalid")
            with self.assertRaises(ValueError):
                ar.emit({self.path: "draft"}, concurrent_edit)
            self.assertEqual(self.path.read_text(), "other writer")
            self.path.unlink()

    def test_replay_rejects_forged_output_in_disposable_fixture(self):
        import shutil
        from unittest.mock import patch
        import yaml

        root = self.path.parent
        (root / "scripts").mkdir()
        checker = ar.ROOT / "scripts/check-multi-review-result.py"
        shutil.copyfile(checker, root / "scripts" / checker.name)
        example = ar.ROOT / "backlog/fixtures/acceptance-packets/artifacts/harness-affecting-review-import.yml"
        template = yaml.safe_load(example.read_text())["AcceptancePacketReviewImport"]
        wrapper_ref = template["target_binding"]["packet_ref"]
        (root / wrapper_ref).parent.mkdir(parents=True)
        shutil.copyfile(ar.ROOT / wrapper_ref, root / wrapper_ref)
        output = root / "fixture.yml"
        for line in template["review_lineage"]:
            line["source_ref"] = "file:fixture.yml"
        target = template["MultiReviewResult"]["target"]
        target["source_refs"] = ["scripts/" + checker.name]
        targets = {}
        for critic in template["MultiReviewResult"]["critics"]:
            key = critic["critic_id"]
            targets[key] = dict(self.target, critic_id=key)
            path = root / (key + ".json")
            ar.capture(path, targets[key], "fixture-" + key, [sys.executable, "-c", "print('sample')"])
            data = json.loads(path.read_text())
            data["review"] = {k: critic.get(k) for k in ar.FIELDS}
            data["review"].update(independent=True, source_refs=target["source_refs"])
            path.write_text(json.dumps(data))
            critic["probe_evidence_refs"] = ["file:" + key + ".yml"]
        original = path.read_text()
        data["probe"]["stdout"] = "incorrect\n"
        data["checksum"] = ar.digest(json.dumps(data["probe"], sort_keys=True))
        path.write_text(json.dumps(data))
        with patch.object(ar, "ROOT", root), patch.object(ar, "require_current"):
            with self.assertRaisesRegex(ValueError, "stdout hash mismatch"):
                ar.assemble(template, output, root, targets, "abc")
            self.assertFalse(output.exists())
            path.write_text(original)
            ar.assemble(template, output, root, targets, "abc")
            self.assertTrue(output.exists())
