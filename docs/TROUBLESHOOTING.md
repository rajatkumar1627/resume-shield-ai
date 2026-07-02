# Troubleshooting

## Backend Health Is Degraded

Symptom: `GET /health` returns `status=degraded`.

Likely cause: AgentField control plane is unreachable or the health agent is not registered.

Resolution:

```powershell
.\scripts\start-agentfield-control-plane.ps1
.\scripts\run-agentfield-workflow-agents.ps1
.\scripts\run-backend.ps1
```

Verification:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

## Port Already In Use

Symptom: startup scripts report an existing listener on ports `8000`, `8001`-`8008`, or `5173`.

Likely cause: stale local demo processes.

Resolution:

```powershell
.\scripts\reset-demo.ps1
.\scripts\start-all.ps1
```

Verification:

```powershell
.\scripts\pre-demo-check.ps1
```

## Backend Python Version Is Wrong

Symptom: scripts throw `Backend uv Python must be 3.13.x`.

Likely cause: the backend environment is pinned to another Python version.

Resolution:

```powershell
cd backend
uv python install 3.13
uv python pin 3.13
uv sync --dev
```

Verification:

```powershell
uv run python --version
```

## Frontend Cannot Load Demo Scenarios

Symptom: the UI shows a backend-unavailable error.

Likely cause: FastAPI is not running on `http://127.0.0.1:8000`.

Resolution:

```powershell
.\scripts\run-backend.ps1
```

Verification:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/demo-scenarios
```

## Malicious Scenario Has No Score Breakdown

Symptom: malicious resume returns `human_review` with no `candidate_profile` or `score_breakdown`.

Likely cause: expected behavior. High-risk prompt injection fails closed and skips extraction.

Resolution: none required.

Verification: confirm `decision.reason_codes` contains `HIGH_SECURITY_RISK`.

## AgentField Gateway Mode Fails

Symptom: evaluation works locally, but fails when `AGENTFIELD_ENABLE_GATEWAY_EVALUATION=true`.

Likely cause: one or more required agents are not registered, inactive, or unavailable through the AgentField execution gateway.

Resolution:

```powershell
.\scripts\run-agentfield-workflow-agents.ps1
.\scripts\pre-demo-check.ps1
```

Verification: check AgentField discovery at `http://127.0.0.1:8080/api/v1/discovery/capabilities`.
