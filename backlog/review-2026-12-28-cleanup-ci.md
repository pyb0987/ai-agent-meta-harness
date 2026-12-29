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

## Publication checkout hygiene

Hosted run 52291157486 installed PyYAML successfully. Of 1092 tests, one
reported an untracked scripts/__pycache__/ after publication. The active
pointer requirement separately blocked release as expected. Disable bytecode
writes only for the Python child that invokes the active packet gate.

With sys.pycache_prefix set to None in a disposable checker-loader probe,
the unmodified invocation wrote check-governance-acceptance.cpython-39.pyc.
The -B invocation loaded the same fixture without writing any bytecode.
The local publication test and both missing and mismatched pointer tests passed.

Search-set verification:

- BEFORE: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-before-20261228121103-419f6b97-yml-fab6460f`.
- AFTER: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-after-20261228121116-419f6b97-yml-e2ef82c7`.

Multi-review:

- Validation layer critic: score 9 PASS. Blocking findings: none. With a fixture-local cache prefix the original checker wrote 90 bytecode files and the revised one wrote zero. Both rejected a malformed pointer.
- Scope critic: score 9 PASS. Blocking findings: none. Removing the single flag restored the baseline script exactly. Both gate calls preserved missing-pointer rejection and the subprocess retained its diagnostics.
- Score handling: Why not 10 is that the local cache layout differs from hosted Linux. Follow-up requires a hosted run.
- Follow-up/residual risk: Confirm checkout cleanliness on GitHub. This flag only affects the checker child.
- Rerun status: PASS for the focused publication and rejection tests and the active suite.
- Final acceptance: ADVISORY PASS for bytecode suppression. Publication still requires the formal packet review.

## Hosted test budget

Both attempts of Actions run 52292318027 hit the 300-second command
timeout in the repository suite. Use the existing --timeout option to give
each CI command up to 900 seconds within the 30-minute job limit. Keep the
local default, permissions, test inventory and acceptance criteria intact.

The new test failed before the workflow edit. The focused workflow,
release runner and missing pointer checks passed afterwards (26 tests).
Comparing --list in CI mode with and without the flag produced no differences.

Search-set verification:

- BEFORE: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-before-20261228122603-6a8f5678-yml-af58608b`.
- AFTER: PASS `python3 scripts/run-search-set.py` recorded at `trace:backlog/repository-search-set.md#search-set-after-20261228122624-6a8f5678-yml-600641e0`.

Multi-review:

- Validation layer critic: score 9 PASS. Blocking findings: none. All 16 commands received 900 seconds. Injecting a repository test timeout returned 124 from the command and failure from the aggregate runner.
- Scope critic: score 9 PASS. Blocking findings: none. Only the timeout argument changed in the workflow. The comparison rejected five mutations to execution, permissions, job limits and comparison base.
- Score handling: Why not 10 is that two slow commands can consume the entire job budget. Follow-up requires checking hosted execution.
- Follow-up/residual risk: Confirm the hosted suite completes within both limits.
- Rerun status: PASS on focused regression and timeout propagation probes.
- Final acceptance: ADVISORY PASS for the CI timeout change only.
