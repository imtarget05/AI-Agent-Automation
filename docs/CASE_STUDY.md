# Making Human-Approved Remediation Claims Durable

## Problem

The existing AIOps flow separates recommendation from a human decision and requires an execution claim before a mutating callback. A check-then-write claim and direct JSON overwrite can allow duplicate claims within one process or leave a truncated approval file after interruption.

## Design and implementation

```text
Human decision ── atomic PENDING transition ──> APPROVED
                                                   │
Remediation callback ── atomic PENDING claim ──> RUNNING
                                                   │
                                       persist via temp + fsync + replace
```

`ApprovalStore` now serializes state transitions with a process-local re-entrant lock, returns copies rather than mutable shared records, and writes a same-directory temporary file before syncing the file, atomically replacing the stored file, and syncing the directory. The approval API uses the store's atomic decision and execution-claim methods. An execution claim is accepted only for an approved, still-pending action; the existing API returns `409` for subsequent claims.

This keeps the repository's JSON format and avoids a new dependency. The alternative of moving approval state to a transactional database would support multi-process coordination, but is outside this local reliability slice.

## Evidence

Baseline commit: `3302a71ac5def79dbafb04411a56f3fa1d17869f`.

Before the change, the focused sequential API regression passed:

```text
$ python3 -m pytest tests/test_security_regressions.py::test_approved_mutation_can_only_be_claimed_once -q
.                                                                        [100%]
1 passed in 0.28s
```

The concurrent regression starts eight threads against one approved request, asserts exactly one successful claim, then creates a new store instance and confirms `RUNNING` survived reload. The existing API regression and RCA fake-router tests also pass:

```text
$ python3 -m pytest tests/test_security_regressions.py::test_approved_mutation_can_only_be_claimed_once tests/test_security_regressions.py::test_approval_execution_claim_is_atomic_and_persists_after_restart tests/agents/test_rca_agent.py -q
........                                                                 [100%]
8 passed in 0.40s
```

The broader initial selection also ran 6 tests and had 4 failures because `qdrant_client` is not installed; those failures occurred while importing unrelated RAG/gateway modules. Dependencies were not installed. See [HANDOFF.md](HANDOFF.md) for the exact command and scope.

## Limits

The lock coordinates threads using the same `ApprovalStore` instance only. It does not coordinate multiple processes or replicas. A process restart preserves the last atomically replaced file, but an action left `RUNNING` after a crash is not automatically reconciled or retried. No live incident, external provider, mutation callback, or top-k RCA accuracy experiment was run. Use a transactional shared store and explicit recovery policy before multi-worker deployment.
