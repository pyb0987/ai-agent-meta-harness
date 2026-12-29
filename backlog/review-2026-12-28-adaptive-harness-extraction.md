# Standalone adaptive harness ownership

The Codex adapter and generated plugin no longer carry the optional skill.
Source, installer and tests belong to pyb0987/adaptive-harness at 3501ac1.
The user link resolves there. Each previous packaged file matched the
standalone copy byte for byte. The test file differed only in its CLI path.

Compared with 2321e826, only the two README pointers differ under the adapter,
generated plugin and sync script. The four original skills and their checks
remain intact. Both index and worktree sync checks passed. The bundle smoke
test passed, as did 113 adapter tests and five standalone tests. The Codex
skills list showed exactly one enabled standalone skill in both project
checkouts. Both prompt probes read the current plan.

Multi-review not required: This scoped reversal of the optional bundled skill restores the original plugin inventory and existing check implementations unchanged. It introduces no new evaluator, release gate, methodology or runtime performance claim. The standalone skill is unchanged.

Search-set verification:

- BEFORE: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-before-20261228101605-ac7c9eba-yml-80e31a37`.
- AFTER: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-after-20261228101653-ac7c9eba-yml-f71bab8f`.
