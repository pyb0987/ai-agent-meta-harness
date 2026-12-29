# Direct review evidence collection

The helper measures probe output and gives each independent reviewer a
separate form. It requires explicit judgment and trusted replay before
producing input for the original importer. Publication remains separate.

Search-set verification:

- BEFORE: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-before-20261229003700-8817ce3c-yml-c7b6c4ec`.
- AFTER: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-after-20261229004059-8817ce3c-yml-5ac58c2b`.

Multi-review:

- Validation critic: score 7 VETO. Blocking findings: duplicate JSON keys could mask a veto and rollback could delete another writer's replacement.
- Validation critic rerun: score 9 PASS. Blocking findings: none after rejecting duplicate keys recursively and checking identity and contents during rollback. Independent tests preserved replacements with different and identical content.
- Scope critic: score 8 VETO. Blocking findings: importing the checker could create untracked bytecode in the publication checkout.
- Scope critic rerun: score 9 PASS. Blocking findings: none. Fresh cache check stayed clean and omission of the trusted replay flag stopped assembly.
- Review quality critic: score 9 PASS. Blocking findings: none within the trusted-reviewer boundary. A recomputed checksum can hide changed output at intake. The added replay test rejects it during assembly.
- Score handling: Initial findings blocked the first draft. Why not 10 is that trusted commands, genuine actor identity, independent reading of claims and single-writer publication are operational requirements. Follow-up is to verify actual submissions against the finalized commit.
- Follow-up/residual risk: Check probe contents before replay. File checksums alone cannot authenticate the reviewer or establish a claim.
- Rerun status: PASS on 113 focused tests including seven collector tests, review import and multi-review CLI coverage.
- Final acceptance: ADVISORY PASS for implementation. Packet review and hosted verification remain separate.
