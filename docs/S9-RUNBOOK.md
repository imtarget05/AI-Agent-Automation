# S9 local verification runbook

## Clean checkout

```sh
git clone --branch s9/ai-approval-reliability https://github.com/imtarget05/AI-Agent-Automation.git
cd AI-Agent-Automation
git status --short --branch
git rev-parse HEAD
```

Record the printed commit SHA with the test and audit output. Tests below make no
provider calls and execute no remediation action.

## Atomic callback result regression

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install pytest fastapi httpx
python -m pytest tests/test_security_regressions.py::test_execution_result_is_recorded_once_under_concurrency -q
```

This test exercises concurrent state recording in
`services/approval_service/store.py`; it does not demonstrate coordination
between processes or replicas.

## Dependency audit

```sh
python -m pip install pip-audit
pip-audit -r requirements.txt
```

The repository's existing full CI separately performs Bandit, full tests, and
the requirements audit. The S9 manual workflow runs only the focused mocked
regression. A local Python 3.12 requirements audit completed but found
44 advisories across five packages; see `docs/HANDOFF.md` and the raw S9
evidence. This dependency set is not audit-clean.

## Product boundary

The JSON store lock is process-local. Recovery/reconciliation of actions left
in `RUNNING` and shared transactional coordination are not implemented. Do not
interpret these local checks as production or multi-worker approval safety.
