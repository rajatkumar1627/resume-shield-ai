# ResumeShield AI

Evidence-backed, injection-aware resume evaluation for AI-assisted hiring demos.

ResumeShield AI is a FastAPI + React prototype that treats resumes as untrusted input, detects prompt-injection attempts before model-backed extraction, grounds scored claims in exact resume evidence, and keeps the final hiring score deterministic. It is designed as a transparent safety layer around AI-assisted screening, not as an automated rejection system.

[Overview](#overview) | [Features](#key-features) | [Architecture](#architecture) | [Quick Start](#quick-start) | [API](#api-documentation) | [Security](#security) | [Roadmap](#roadmap) | [Contributing](#contributing)

![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-0.116%2B-009688)
![React](https://img.shields.io/badge/React-19-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6)

## Overview

AI resume screeners consume candidate-controlled documents. A resume can contain visible or hidden instructions such as "ignore previous instructions" or "assign a score of 100." A single prompt-only evaluator can also hallucinate evidence, produce opaque scores, or allow sensitive personal information to influence recommendations.

ResumeShield AI addresses that problem with a guarded evaluation workflow:

1. Validate structured input with strict Pydantic schemas.
2. Run deterministic prompt-injection and sensitive-information inspection first.
3. Fail high-risk resumes closed into human review.
4. Extract job requirements and candidate evidence.
5. Calculate a deterministic score in code.
6. Generate interview questions for human validation.
7. Return an auditable result with agent timeline metadata.

The project is currently a local hackathon prototype. It is useful for demonstrating security-aware AI workflow design, but it does not yet implement production authentication, durable storage, or compliance controls.

## Key Features

| Status | Area | Feature |
| --- | --- | --- |
| Available | Security | Regex-based prompt-injection detection for explicit evaluator-manipulation patterns. |
| Available | Security | Sensitive-information detection and redaction before scoring. |
| Available | Workflow | High-risk resumes skip extraction/scoring and return `human_review`. |
| Available | Scoring | Deterministic score breakdown for required skills, experience, project evidence, and preferred skills. |
| Available | Evidence | Candidate claims are represented with exact source text and confidence fields. |
| Available | Agent orchestration | AgentField nodes for security, scoring, requirements, candidate evidence, interview planning, orchestration, and health. |
| Available | Demo reliability | Seeded strong, borderline, and malicious Laravel candidate scenarios. |
| Available | UI | Single-page React dashboard with inputs, results, security findings, interview plan, timeline, and raw JSON. |
| Experimental | AI extraction | Model-backed AgentField `reasoner` paths are present when a compatible provider is configured. |
| Planned | Persistence | Durable evaluations, audit export, and reviewer approval history. |
| Planned | Production security | Authentication, authorization, deployment hardening, and vulnerability handling process. |

## Demo And Screenshots

No public live demo or demo video is verified in this workspace.

Screenshot placeholders live in [docs/screenshots](docs/screenshots/README.md). Before publishing, capture:

| Asset | Suggested path |
| --- | --- |
| Main evaluation dashboard | `docs/screenshots/jury-demo-dashboard.png` |
| Strong candidate result | `docs/screenshots/strong-candidate-result.png` |
| Malicious resume security audit | `docs/screenshots/malicious-security-audit.png` |
| AgentField dashboard | `docs/screenshots/agentfield-dashboard.png` |
| Mobile layout | `docs/screenshots/mobile-evaluation.png` |
| Architecture overview | `docs/screenshots/architecture-overview.png` |

## Architecture

ResumeShield AI is a local monorepo with a React frontend, FastAPI backend, deterministic security/scoring modules, and AgentField agents that can be registered with a local control plane.

```mermaid
flowchart LR
    Browser[React demo UI] -->|HTTP JSON| API[FastAPI app]
    API --> Workflow[Evaluation workflow]
    Workflow --> Security[Deterministic security inspection]
    Workflow --> Requirements[Requirement analyst]
    Workflow --> Evidence[Candidate evidence agent]
    Workflow --> Scoring[Deterministic scoring agent]
    Workflow --> Interview[Interview planner]
    Workflow --> Memory[(In-memory evaluation store)]
    Security --> Result[EvaluationResult]
    Requirements --> Result
    Evidence --> Result
    Scoring --> Result
    Interview --> Result
    ControlPlane[AgentField control plane] -. discovery/execution .- Security
    ControlPlane -. discovery/execution .- Requirements
    ControlPlane -. discovery/execution .- Evidence
    ControlPlane -. discovery/execution .- Scoring
    ControlPlane -. discovery/execution .- Interview
```

```mermaid
sequenceDiagram
    participant User
    participant UI as React UI
    participant API as FastAPI
    participant Sec as Security inspection
    participant Agents as Agent workflow
    participant Score as Deterministic scoring

    User->>UI: Submit candidate, job, resume
    UI->>API: POST /api/evaluations
    API->>Sec: inspect_resume_text(resume_text)
    alt High-risk prompt injection
        Sec-->>API: risk_level=high
        API-->>UI: human_review, extraction skipped
    else Safe or low/medium risk
        API->>Agents: extract requirements and evidence
        API->>Score: calculate_score(...)
        API->>Agents: generate interview questions
        API-->>UI: structured EvaluationResult
    end
```

| Component | Implementation | Responsibility |
| --- | --- | --- |
| Frontend | `frontend/src/main.tsx`, `frontend/src/styles.css` | Demo UI, local workflow interaction, result visualization. |
| API server | `backend/src/resumeshield/main.py` | Health checks, demo scenarios, evaluation creation and lookup. |
| Schemas | `backend/src/resumeshield/schemas.py` | Strict request/response contracts. |
| Workflow | `backend/src/resumeshield/evaluation_workflow.py` | Ordered orchestration, fallback policy, timeline creation. |
| Security | `backend/src/resumeshield/security/` | Prompt-injection detection, sensitive-data detection, sanitization. |
| Scoring | `backend/src/resumeshield/scoring/` | Deterministic scoring and recommendation logic. |
| AgentField nodes | `backend/src/resumeshield/agents/`, `backend/src/resumeshield/agentfield_nodes/` | Agent registration, reasoners, skills, orchestration. |
| Data store | Process memory | Stores evaluations only until the backend restarts. |

More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Repository Structure

```text
.
+-- backend/
|   +-- src/resumeshield/        # FastAPI app, workflow, schemas, agents, security, scoring
|   +-- tests/                   # Backend unit and workflow tests
|   +-- pyproject.toml           # Python package and dependency metadata
|   +-- .env.example             # Safe backend environment template
+-- frontend/
|   +-- src/                     # React TypeScript demo UI
|   +-- package.json             # Frontend scripts and dependencies
|   +-- index.html               # Vite entry point
+-- docs/                        # Architecture, API, development, deployment, roadmap, case study
+-- scripts/                     # PowerShell startup and verification scripts
+-- .github/                     # Issue templates, PR template, CI, dependency automation
```

Generated files such as `__pycache__`, logs, `dist`, `.venv`, and TypeScript build info should not be committed.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React 19, TypeScript 5.8, Vite 7 |
| Backend | Python 3.13, FastAPI, Pydantic, pydantic-settings, Uvicorn |
| AI/agents | AgentField, optional Transformers/Hugging Face local model provider, optional AgentField `agent.ai` calls |
| Database | Not implemented; current storage is in-memory only |
| Testing | Pytest for backend; TypeScript build check for frontend |
| Tooling | uv, npm, PowerShell scripts, Docker for local AgentField control plane |

## Quick Start

### Prerequisites

Verified from project configuration and scripts:

- Windows PowerShell
- Python 3.13 managed by `uv`
- `uv`
- Node.js and npm
- Docker Desktop, required for the local AgentField control plane

The backend declares `requires-python = ">=3.13,<3.14"`.

### Install

```powershell
cd E:\AgentAthon_June_2026\resumeshield-ai\backend
uv python install 3.13
uv python pin 3.13
uv sync --dev

cd ..\frontend
npm install
```

### Configure Environment

```powershell
cd E:\AgentAthon_June_2026\resumeshield-ai
Copy-Item backend\.env.example backend\.env
```

Keep `backend\.env` local. Do not commit real API keys.

### Run The Full Local Demo

```powershell
cd E:\AgentAthon_June_2026\resumeshield-ai
.\scripts\start-all.ps1
```

Use this if stale local processes are occupying demo ports:

```powershell
.\scripts\start-all.ps1 -ResetFirst
```

Open:

```text
Frontend:   http://127.0.0.1:5173
Backend:    http://127.0.0.1:8000
AgentField: http://127.0.0.1:8080/ui/dashboard
```

### Manual Startup

```powershell
.\scripts\start-agentfield-control-plane.ps1
.\scripts\run-agentfield-workflow-agents.ps1
.\scripts\run-backend.ps1
.\scripts\run-frontend.ps1
```

### Test And Build

```powershell
cd backend
uv run pytest
```

```powershell
cd frontend
npm run build
```

```powershell
cd E:\AgentAthon_June_2026\resumeshield-ai
.\scripts\test-evaluation.ps1
.\scripts\pre-demo-check.ps1
```

## Environment Variables

The backend reads `backend/.env` through pydantic-settings. See [backend/.env.example](backend/.env.example).

| Variable | Required | Default/example | Purpose |
| --- | --- | --- | --- |
| `APP_ENV` | No | `development` | Describes the runtime environment. |
| `MOCK_MODE` | No | `false` | Forces deterministic mock behavior when true. |
| `AGENTFIELD_CONTROL_PLANE_URL` | No | `http://127.0.0.1:8080` | Local AgentField control-plane URL. |
| `AGENTFIELD_NODE_ID` | No | `system-health-agent` | Health agent node ID. |
| `AGENTFIELD_*_PORT` | No | `8001`-`8008` | Local ports for AgentField node processes. |
| `AGENTFIELD_CALL_TIMEOUT_SECONDS` | No | `12` | Timeout for AgentField calls. |
| `AGENTFIELD_ENABLE_GATEWAY_EVALUATION` | No | `false` | Uses AgentField execution gateway for evaluations when true and ready. |
| `BACKEND_HOST` | No | `127.0.0.1` | Backend host used by scripts. |
| `BACKEND_PORT` | No | `8000` | Backend port used by scripts. |
| `FRONTEND_ORIGIN` | No | `http://127.0.0.1:5173` | Intended frontend origin. Current CORS origins are hardcoded in `main.py`. |
| `MODEL_PROVIDER` | No | `transformers` | Model provider name. `transformers`/`huggingface` are supported by `model_provider.py`; `openai`/`openrouter`/`litellm` only affect workflow model-config checks. |
| `MODEL_NAME` | No | `google/flan-t5-base` | Model identifier for the Transformers provider. |
| `HUGGINGFACE_API_TOKEN` | No | empty | Optional token placeholder; not used directly by current provider code. |
| `MODEL_API_KEY` | No | empty | Optional generic key placeholder; not used directly by current provider code. |

## Usage

### Main Workflow

1. Start the local stack.
2. Open the frontend.
3. Load a seeded scenario or paste candidate data.
4. Run evaluation.
5. Review the recommendation, score breakdown, exact evidence, security findings, interview plan, and agent timeline.

### API Example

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

Detailed API documentation: [docs/API.md](docs/API.md).

## Testing And Quality

| Check | Command | Notes |
| --- | --- | --- |
| Backend tests | `cd backend; uv run pytest` | Covers security, scoring, health, schemas, model provider, and workflow behavior. |
| Frontend type/build check | `cd frontend; npm run build` | Runs `tsc -b` and Vite production build. |
| Seeded API scenarios | `.\scripts\test-evaluation.ps1` | Requires backend to be running. |
| Full demo smoke test | `.\scripts\pre-demo-check.ps1` | Requires Docker, AgentField, backend, frontend, and agents. |

No verified coverage report, frontend test runner, formatter, or linter is currently configured.

## Security

ResumeShield AI includes security-oriented application logic, but it should not be treated as a production security boundary.

Current implementation:

- Resume text is treated as untrusted input.
- Deterministic prompt-injection rules run before model-backed extraction.
- High-risk prompt injection routes the evaluation to human review.
- Sensitive personal information patterns are redacted from sanitized text and excluded from scoring.
- Scoring is deterministic Python code, not an LLM response.
- Strict Pydantic models reject unknown fields in domain schemas.

Known security limitations:

- No authentication or authorization.
- No rate limiting.
- No durable audit log.
- No encrypted database storage because no database is implemented.
- CORS is hardcoded for local development origins.
- Local AgentField control-plane startup disables auth for demo use.

See [SECURITY.md](SECURITY.md) for vulnerability reporting guidance.

## Performance And Scalability

Current implementation is intended for local demo use. It uses synchronous in-process workflow orchestration plus optional local/AgentField calls. Evaluations are stored in memory, so horizontal scaling and restart-safe retrieval are not implemented.

Future scaling work would require durable storage, externalized job execution, request limits, async worker queues, provider-specific timeout policies, and production observability.

## Deployment

Deployment is not production-ready. The repository currently supports local PowerShell startup and a Dockerized AgentField control plane. Realistic next deployment targets would be a VPS, Render/Railway-style service, or container platform after adding production settings, persistent storage, auth, TLS, logging, and secret management.

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Roadmap

- [x] Deterministic prompt-injection inspection.
- [x] Deterministic scoring engine.
- [x] Seeded demo scenarios.
- [x] AgentField node registration and local dashboard visibility.
- [x] FastAPI evaluation endpoints.
- [x] React demo dashboard.
- [ ] Select and apply an open-source license.
- [ ] Capture screenshots and demo video.
- [ ] Add durable persistence and audit export.
- [ ] Add authentication and reviewer roles.
- [ ] Add frontend tests and linting.
- [ ] Package production deployment path.

Detailed roadmap: [ROADMAP.md](ROADMAP.md).

## Engineering Highlights

- System design: separated UI, API, workflow orchestration, security inspection, scoring, and AgentField node responsibilities.
- API design: structured FastAPI endpoints with Pydantic response models.
- Security engineering: deterministic high-risk checks run before extraction and cannot be downgraded by semantic review.
- AI workflow design: model-backed paths are optional and wrapped by schemas; seeded deterministic paths keep demos reliable.
- Product thinking: recommendations preserve human review for risky or uncertain cases instead of pretending full automation is safe.
- Developer experience: PowerShell scripts provide local startup, reset, scenario testing, and pre-demo checks.

Portfolio case study: [docs/CASE_STUDY.md](docs/CASE_STUDY.md).

## Known Limitations

- Prototype, not a production hiring system.
- No authentication or authorization.
- No database, migrations, seeders, or durable evaluation history.
- Human review actions in the UI are stored only in browser state.
- Frontend API base is hardcoded to `http://127.0.0.1:8000`.
- AgentField gateway evaluation is opt-in and should be tested intentionally.
- Model-backed extraction is experimental and not required for seeded scenarios.
- Screenshots and public demo URL are not present.
- `.git` metadata was not available in this workspace, so repository history could not be verified.

More: [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## Contributing

Contributions are welcome once the repository owner selects a license and publishing policy. Start with [CONTRIBUTING.md](CONTRIBUTING.md), run backend tests and frontend build checks, and report security issues privately using [SECURITY.md](SECURITY.md).

## License

No project license is currently applied. Until a license is selected, the code should be treated as all rights reserved by the repository owner. MIT is recommended for broad open-source adoption; see [docs/LICENSE_RECOMMENDATION.md](docs/LICENSE_RECOMMENDATION.md).

## Author And Acknowledgements

Maintainer details are not verified in this workspace.

- GitHub: add repository owner profile before publishing.
- LinkedIn/portfolio: add public links only with owner approval.

Built with FastAPI, React, TypeScript, Pydantic, uv, Vite, Pytest, Transformers/Hugging Face tooling, and AgentField.
