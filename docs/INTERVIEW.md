# Interview Notes — AI-Agent-Automation

## Evidence-backed walkthrough

- **Entry point:** `services/approval_service/main.py::claim_execution` handles `POST /approvals/{approval_id}/execution/start`.
- **State invariant:** `services/approval_service/store.py::ApprovalStore.claim_execution` changes `execution_status` from `PENDING` to `RUNNING` only when the parent approval is `APPROVED`.
- **Persistence:** `_save` writes and flushes a same-directory temporary JSON file, fsyncs it, then atomically replaces the stored file.
- **Regression proof:** `tests/test_security_regressions.py::test_approval_execution_claim_is_atomic_and_persists_after_restart` runs eight concurrent claims and reloads the store from disk. The focused API and RCA tests report 8 passed.

## Questions to answer precisely

1. Why use an atomic store method rather than checking and changing the model in the route?
2. Which failure does `os.replace` prevent, and which multi-process failure does the process-local lock not prevent?
3. What should happen to an action left `RUNNING` after a worker crash? This change records it but does not recover or redispatch it.
4. Why does this not prove RCA accuracy or production safety? No labeled incident experiment or live infrastructure was run.
5. What is the next architectural step? A transactional, shared approval database plus a crash-recovery state machine and deterministic callback tests.

## Attribution boundary

The evidence supports a narrow local approval-state reliability change. It does not establish ownership of all existing agents, providers, infrastructure adapters, or upstream frameworks in the repository.
