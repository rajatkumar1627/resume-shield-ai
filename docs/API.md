# API Documentation

Base URL for local development:

```text
http://127.0.0.1:8000
```

Authentication is not implemented.

## Error Format

FastAPI validation errors use the default FastAPI 422 response shape. `GET /api/evaluations/{evaluation_id}` returns:

```json
{
  "detail": "Evaluation not found"
}
```

## `GET /health`

Returns backend and AgentField health information.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Response fields include:

- `status`: `healthy` or `degraded`
- `backend`: currently `healthy` when the API process is responding
- `agentfield`: control-plane connectivity and registration details
- `agentfield_connected`: true only when the control plane is reachable and the health agent is registered
- `mock_mode`
- `timestamp`

## `GET /api/demo-scenarios`

Returns seeded local demo inputs.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/demo-scenarios
```

Each item includes:

- `id`
- `candidate_name`
- `job_description`
- `resume_text`

## `POST /api/evaluations`

Creates an in-memory evaluation result.

Request:

```json
{
  "candidate_name": "Priya Nair",
  "job_description": "Senior Laravel Developer requiring Laravel, PHP, MySQL, REST API, testing, and 4 years experience.",
  "resume_text": "Priya Nair has 6 years building Laravel PHP applications with MySQL, REST APIs, PHPUnit, Docker, Redis, and AWS."
}
```

PowerShell:

```powershell
$body = @{
  candidate_name = "Priya Nair"
  job_description = "Senior Laravel Developer requiring Laravel, PHP, MySQL, REST API, testing, and 4 years experience."
  resume_text = "Priya Nair has 6 years building Laravel PHP applications with MySQL, REST APIs, PHPUnit, Docker, Redis, and AWS."
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/evaluations `
  -ContentType "application/json" `
  -Body $body
```

Response:

```json
{
  "evaluation_id": "eval_example",
  "workflow_id": null,
  "execution_id": null,
  "created_at": "2026-06-27T00:00:00Z",
  "candidate_name": "Priya Nair",
  "decision": {
    "recommendation": "shortlist",
    "score": 97.5,
    "confidence": 1,
    "reason_codes": ["STRONG_MATCH"],
    "explanation": "Candidate strongly matches required skills with supporting evidence."
  },
  "model_provider": "transformers",
  "mock_mode": true
}
```

The real response also contains `job_requirements`, `candidate_profile`, `security_audit`, `score_breakdown`, `interview_questions`, `agent_timeline`, and `warnings`.

## `GET /api/evaluations/{evaluation_id}`

Returns an evaluation created during the current backend process lifetime.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/evaluations/eval_example
```

Limitations:

- Results are stored in memory.
- Results disappear when the backend restarts.
- No pagination is implemented.
- No rate limit headers are implemented.
- No API version prefix is implemented.

## `POST /agents/system-health-agent/skills/health_check`

Proxies a health check through the AgentField execution endpoint.

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/agents/system-health-agent/skills/health_check `
  -ContentType "application/json" `
  -Body "{}"
```
