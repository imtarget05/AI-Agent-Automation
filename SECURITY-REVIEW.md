# S9 dependency security review

## Scope and evidence

This is a dependency and source-path review for the S9 closeout, not a general
production security certification. The full audit used `pip-audit -r
requirements.txt` under an isolated Python 3.12 resolver. It returned 44
advisory records across five packages; `pip-audit --local` in the separate
focused test environment reported no known vulnerabilities, but that local
environment is not a substitute for auditing the declared requirements.

The raw commands and outputs are indexed in the session evidence artifact
`S9-source-evidence.txt`. The full requirements result is
`AI-Agent-Automation-requirements-audit.log`.

## Findings

| Severity | Package / declared source | Finding | Source applicability / disposition |
|---|---|---|---|
| Critical | `litellm>=1.10.1` (`requirements.txt`); resolved 1.83.0 | `PYSEC-2026-391` / `CVE-2026-42208` describes unauthenticated SQL injection through LiteLLM Proxy API-key verification. | The application imports LiteLLM as an SDK in `shared/llm.py`; repository source does not start or route requests to a LiteLLM proxy. A version floor upgrade conflicted with the repository's pinned OpenTelemetry 1.20 stack during dependency resolution. Keep this as an unresolved dependency risk, not a clean audit. |
| High | `protobuf>=4.25.0` (`requirements.txt`); resolved 4.25.9 | `PYSEC-2026-1805` / `CVE-2026-0994` can exhaust recursion while `google.protobuf.json_format.ParseDict()` parses nested `Any` messages. | No `ParseDict` or `google.protobuf.json_format` call was found in the repository. The fixed protobuf floor conflicts with `opentelemetry-exporter-otlp-proto-grpc==1.20.0`; defer a coordinated telemetry/protobuf compatibility update. |
| High | `litellm>=1.10.1` (`requirements.txt`); resolved 1.83.0 | `GHSA-g5ff-637f-6q2m` describes arbitrary local file reads through LiteLLM Proxy `/utils/transform_request`; fixed upstream in 1.95.0. | The vulnerable proxy route is not hosted by this application. The SDK dependency remains in the full audit, so production environments must not expose LiteLLM Proxy using this resolved version. |
| Medium / lower severity advisories | OpenTelemetry API 1.20.0, pytest 8.2.2, urllib3 1.26.20, and other LiteLLM advisories | The full audit reported the remaining records and suggested fixed versions in its raw output. Some are in dev/transitive packages or proxy-only code paths. | Not batch-upgraded: doing so would exceed the narrow S9 fix and can change the pinned telemetry/dependency compatibility surface. Full dependency audit remains failing. |

## Changes made in this closeout

- Raised the declared pypdf floor from 4.2.0 to 7.2.0; the isolated local
  environment audit then reported no known vulnerabilities.
- Removed unused `python-jose` and `python-multipart` requirements after
  confirming no source imports or form-upload endpoints. This removes the
  resolved critical algorithm-confusion and high ReDoS packages from the
  declared set.
- Did not claim the entire requirements set is clean. The full dependency
  audit remains a release blocker until the telemetry/protobuf and LiteLLM
  dependency stack is intentionally updated and validated together.

## Readiness boundary

Do not treat the repository as production-ready on the basis of the focused
mock tests or the isolated local audit. The S9 gate covers only a local
approval-store regression. It does not expose a LiteLLM proxy, exercise
untrusted protobuf `Any` JSON parsing, validate a full dependency install,
or demonstrate live-provider/API behavior.
