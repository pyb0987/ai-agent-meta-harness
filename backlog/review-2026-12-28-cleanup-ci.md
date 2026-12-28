# Cleanup PR release checks

GitHub run 52290658572 reported missing yaml imports and missing publication evidence.
Install the dependency before verification and preserve all release requirements.
The wrapper subprocess failures also require a hosted rerun.

Multi-review:

- Validation layer critic: score 9 PASS. Blocking findings: none for dependency installation. A site-disabled interpreter failed importing the gate test. With PyYAML 6.0.3 the missing pointer still blocked release.
- Scope and anti-bloat critic: score 9 PASS. Blocking findings: none for the proposed dependency step. An injected bundled skill path failed the scope check. The documentation branch contained only the expected four paths before CI work.
- Score handling: Why not 10 is that the hosted Python version floats and the availability of wheels depends on the runner.
- Follow-up/residual risk: Require hosted execution. The local tests cannot certify hosted compatibility.
- Rerun status: PASS on the repository search set. Hosted CI remains the release check.
- Final acceptance: ADVISORY PASS for the scoped dependency change.

Search-set verification:

- BEFORE: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-before-20261228120316-1748f656-yml-e61c7b55`.
- AFTER: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-after-20261228120350-1748f656-yml-48ad8862`.
