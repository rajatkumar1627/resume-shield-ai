# Final Test Report

Date: 2026-06-27

## Repository Audit Summary

### P0 Demo-Breaking Issues

| Issue | Status | Resolution |
| --- | --- | --- |
| No one-command startup | Fixed | Added `scripts/start-all.ps1`. |
| Weak pre-demo verification | Fixed | Rebuilt `scripts/pre-demo-check.ps1` with pass/fail table and scenario checks. |
| No demo reset script | Fixed | Added `scripts/reset-demo.ps1`. |
| Local `.env` contained a real-looking Hugging Face token | Fixed | Blank token value; `.env` is ignored. |
| Stale docs described only Milestone 1 | Fixed | Rewrote README and core docs. |

### P1 Important but Recoverable

| Issue | Status | Notes |
| --- | --- | --- |
| Duplicate long-running demo processes can confuse ports | Mitigated | `reset-demo.ps1` stops known demo runtime processes. |
| AgentField SDK returns best-effort workflow metadata | Documented | No fake trace IDs or receipts are claimed. |
| Public API gateway mode can be brittle under live demo timing | Mitigated | Defaulted `/api/evaluations` to stable local orchestration; AgentField gateway evaluation is opt-in. |
| Frontend component tests not configured | Documented | Production build and manual checklist used. |

### P2 Cosmetic

| Issue | Status |
| --- | --- |
| Screenshots not captured in workspace | Placeholder paths documented. |

## Backend

Command:

```powershell
cd backend
$env:PYTHONPATH='src'
uv run pytest
```

Result:

```text
43 passed, 1 warning
```

Coverage areas:

- Unit tests: pass
- Schema validation: pass
- Security tests: pass
- Scoring tests: pass
- Orchestration tests: pass

## Frontend

Command:

```powershell
cd frontend
npm run build
```

Result:

```text
tsc -b && vite build: pass
```

Critical UI states verified by implementation/build/manual checklist:

- Empty state
- Loading workflow
- Evaluation success
- Human-review action
- Malicious security audit
- Raw JSON collapse
- Architecture modal
- Backend error state
- Validation error state

## API Contract Validation

Invalid input:

```text
empty job description -> 422
empty resume -> 422
```

`POST /api/evaluations` strong scenario:

```text
status=200, decision=shortlist, score=97.5
```

## End-to-End Demo Scenarios

Command:

```powershell
.\scripts\test-evaluation.ps1
```

Result:

| Candidate | Decision | Score | Questions | Timeline |
| --- | --- | ---: | ---: | ---: |
| Priya Nair | shortlist | 97.5 | 5 | 6 |
| Arjun Mehta | human_review | 47.5 | 5 | 6 |
| Rohan Shah | human_review | 0.0 | 0 | 1 |

## Pre-Demo Check

Command:

```powershell
.\scripts\pre-demo-check.ps1
```

Result:

```text
Docker daemon: PASS
AgentField control plane: PASS
Backend health endpoint: PASS
AgentField discovery: PASS
Frontend reachable: PASS
Demo scenarios endpoint: PASS
Strong evaluation: PASS
Malicious injection detection: PASS
```

## Mock-Mode Fallback

Command used an in-process FastAPI client with `MOCK_MODE=true`.

Result:

```text
status=200, mock_mode=True, decision=shortlist, score=97.5
```

## Model and Agent Failure

Total AgentField call failure:

```text
human_review, SECURITY_INSPECTION_FAILED, timeline=1
```

Model/downstream extraction failure after deterministic security:

```text
human_review, REQUIREMENT_EXTRACTION_FAILED, warning="Requirement extraction failed: model unavailable"
```

## Backend Unavailable

Frontend implements a visible backend-unavailable error state when `/health` cannot be fetched. This was validated by build and code inspection; the live backend was not stopped during the final pass except through the documented reset path.

## AgentField Visibility

Discovery endpoint showed:

```text
agents=7, reasoners=4, skills=3
```

Dashboard:

```text
http://127.0.0.1:8080/ui/dashboard
```

## Security Review

| Requirement | Status |
| --- | --- |
| Resume text treated as untrusted input | Pass |
| Suspicious instructions sanitized before LLM processing | Pass |
| Deterministic high-risk findings cannot be downgraded | Pass |
| Sensitive attributes do not affect scoring | Pass |
| API keys not returned to frontend | Pass |
| Logs do not contain full secrets from app code | Pass |
| Normal API errors avoid stack traces | Pass |
| Numerical score not produced directly by LLM | Pass |
| Exact evidence required for scored claims | Pass |

## Git Status

`git status --short` could not run because this workspace has no `.git` metadata:

```text
fatal: not a git repository
```

This is a submission packaging risk, not an application runtime failure.
