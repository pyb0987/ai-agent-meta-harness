"""Capture reviewer-run probes and assemble independent submissions for governance import."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("governance_checker", ROOT / "scripts/check-governance-acceptance.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

FIELDS = """independent critic_type persona scope anti_scope attack_surface primary_failure_mode
frame_challenge score verdict blocking_findings false_green_risk invariant_checked validation_layer
probe_result probe_interpretation evidence source_refs why_not_10 residual_risk_disposition""".split()


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def emit(files, validate=None):
    created = []
    try:
        for path, text in files.items():
            with path.open("x", encoding="utf-8") as stream:
                created.append((path, os.fstat(stream.fileno()), text))
                stream.write(text)
        if validate:
            validate()
    except BaseException:
        for path, original, text in created:
            try:
                if os.path.samestat(original, path.lstat()) and path.read_bytes() == text.encode():
                    path.unlink()
            except FileNotFoundError:
                continue
        raise


def capture(path, target, actor, argv):
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    if not argv or not actor.strip():
        raise ValueError("Provide your identity and a trusted probe command after --")
    result = subprocess.run(argv, cwd=ROOT, capture_output=True, timeout=120)
    probe = dict(target=target, actor=actor, date=gate.today().isoformat(),
                 probe_command=shlex.join(argv), probe_exit_code=result.returncode,
                 stdout=result.stdout.decode(), stderr=result.stderr.decode())
    record = dict(probe=probe, checksum=digest(json.dumps(probe, sort_keys=True)),
                  review=dict.fromkeys(FIELDS))
    emit({path: json.dumps(record, indent=2) + "\n"})
    print(path)
    return result.returncode


def unique_keys(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Duplicate JSON field: {key}")
        fields[key] = value
    return fields


def read_review(path, target):
    if path.is_symlink():
        raise ValueError(f"Symlinked submission: {path}")
    record = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    probe, review = record["probe"], record["review"]
    if (probe["target"] != target or probe["probe_exit_code"] != 0
            or record["checksum"] != digest(json.dumps(probe, sort_keys=True))):
        raise ValueError(f"Stale, failed or changed probe: {path}")
    if (set(review) != set(FIELDS) or review["independent"] is not True
            or review["verdict"] != "pass" or review["blocking_findings"] != []
            or type(review["score"]) is not int or review["score"] not in (9, 10)
            or any(v is None or (isinstance(v, str) and not v.strip()) for v in review.values())):
        raise ValueError(f"Incomplete or blocking review: {path}. Preserve findings and resolve before import.")
    return probe, review


def require_current(head):
    if gate.git_ref_commit(ROOT, "HEAD") != head:
        raise ValueError("HEAD differs from the finalized packet")
    subprocess.run(["git", "diff", "--exit-code", "--quiet", "HEAD"], cwd=ROOT, check=True)


def assemble(wrapper, output, directory, targets, head):
    multi = wrapper["MultiReviewResult"]
    transcripts = {}
    roles = {}
    for critic, line in zip(multi["critics"], wrapper["review_lineage"]):
        key = critic["critic_id"]
        probe, review = read_review(directory / (key + ".json"), targets[key])
        actor = probe["actor"].strip()
        roles.setdefault(review["critic_type"], set()).add(actor.casefold())
        del review["independent"]
        critic.update(review, actor=actor, date=probe["date"], veto=review["verdict"] == "veto",
                      probe_command=probe["probe_command"], probe_exit_code=probe["probe_exit_code"],
                      probe_run=True, reason_no_probe=None)
        for field in line.keys() & critic.keys():
            line[field] = critic[field]
        line["disposition"] = critic["residual_risk_disposition"]
        transcript = gate.review_template_probe_transcript(
            command=critic["probe_command"], source_ref=line["source_ref"],
            packet_ref=wrapper["target_binding"]["packet_ref"], source_refs=critic["source_refs"])
        transcript.update(generated_by=actor, date=probe["date"], probe_exit_code=probe["probe_exit_code"])
        for stream in ("stdout", "stderr"):
            transcript[stream] = probe[stream]
            transcript[stream + "_sha256"] = digest(probe[stream])
        path = ROOT / critic["probe_evidence_refs"][0].removeprefix("file:")
        transcripts[path] = transcript

    if not roles.get("validation_layer") or not roles.get("review_quality") or (
            roles["validation_layer"] & roles["review_quality"]):
        raise ValueError("Separate validation and review-quality reviewers are required")
    multi["target"]["summary"] = f"Independent review of {head} against {wrapper['target_binding']['baseline_ref']}"
    multi["review_id"] = "mr-" + wrapper["target_binding"]["packet_id"] + "-agents"
    multi["lifecycle"] = "finalized"
    multi["reported_final_verdict"] = multi["critics"][0]["verdict"].upper()
    gate.refresh_review_lineage_marker(wrapper)

    packet_ref = wrapper["target_binding"]["packet_ref"]
    packet_hash = gate.file_sha256(ROOT / packet_ref)
    report = gate.review_import_document_text(wrapper)
    files = {output: report}
    for path, transcript in transcripts.items():
        transcript.update(packet_sha256=packet_hash, result_digest=digest(report))
        files[path] = gate.probe_transcript_document_text(transcript)

    def validate():
        require_current(head)
        # Use the repository validator with packet context and live command replay.
        check = importlib.util.spec_from_file_location("report", ROOT / "scripts/check-multi-review-result.py")
        validator = importlib.util.module_from_spec(check)
        check.loader.exec_module(validator)
        verdict, errors = validator.derive_verdict(
            multi, replay_probe_commands=True, result_ref="file:" + output.relative_to(ROOT).as_posix(),
            packet_ref=packet_ref, packet_sha256=packet_hash, result_digest=digest(report))
        require_current(head)
        if errors or verdict != "PASS":
            raise ValueError("\n".join(errors) or verdict)

    emit(files, validate)
    print("Prepared for separate review and import:", output.relative_to(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("directory", type=Path, help="Private scratch directory for submissions")
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list")
    probe = actions.add_parser("capture")
    probe.add_argument("critic_id")
    probe.add_argument("actor")
    probe.add_argument("command", nargs=argparse.REMAINDER)
    actions.add_parser("assemble").add_argument("--replay-trusted-probes", action="store_true", required=True)
    args = parser.parse_args()
    path = args.packet.resolve(strict=True)
    ref = path.relative_to(ROOT).as_posix()
    packet = gate.load_packet(path)
    meta = packet["meta"]
    if (meta["lifecycle"] != "finalized" or meta["mode"] != "base-ref"
            or gate.pointer_packet_ref_error(ref) or path.stem != meta["packet_id"]):
        raise ValueError("Expected a finalized archive base-ref packet")
    head = packet["result"]["evidence"]["accepted_head_commit"]
    require_current(head)
    output = ROOT / "archive/v2/artifacts" / (path.stem + "-review-import.yml")
    if gate.repo_path_has_symlink(ROOT, output):
        raise ValueError("Refusing a symlinked output")
    wrapper, _ = gate.review_template_wrapper(packet, root=ROOT, packet_ref=ref,
                                              source_ref="file:" + output.relative_to(ROOT).as_posix())
    targets = {key: dict(head=head, digest=wrapper["target_binding"]["review_target_digest"], critic_id=key)
               for key in wrapper["MultiReviewResult"]["required_critics"]}
    if not targets:
        raise ValueError("No required review scopes")
    if args.action == "list":
        print(head, *targets, sep="\n")
    elif args.action == "capture":
        target = targets[args.critic_id]
        args.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        return capture(args.directory / (args.critic_id + ".json"), target, args.actor, args.command)
    else:
        assemble(wrapper, output, args.directory, targets, head)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, gate.PacketError) as exc:
        sys.exit(f"Review collection stopped: {exc}")
