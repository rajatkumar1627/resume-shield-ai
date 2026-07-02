# Architecture

ResumeShield AI is a local prototype for security-aware, evidence-backed resume evaluation. The architecture separates user experience, HTTP API, workflow orchestration, deterministic safety checks, deterministic scoring, and optional AgentField/model-backed processing.

## System Context

```mermaid
flowchart TB
    User[Reviewer or demo operator] --> Browser[React TypeScript UI]
    Browser -->|HTTP JSON| API[FastAPI application]
    API --> Workflow[Evaluation workflow]
    Workflow --> Security[Security inspection]
    Workflow --> Extractors[Requirement and evidence extraction]
    Workflow --> Scoring[Deterministic scoring]
    Workflow --> Interview[Interview planning]
    Workflow --> Store[(Process memory)]
    API --> Health[Health endpoint]
    Workflow -. optional .-> AgentField[AgentField control plane]
    AgentField -. discovery and execution .-> Agents[Registered local agents]
```

## Major Components

| Component | Path | Responsibility |
| --- | --- | --- |
| React UI | `frontend/src/main.tsx` | Collect input, load seeded scenarios, display evaluation results and errors. |
| Styles | `frontend/src/styles.css` | Responsive demo UI styling. |
| FastAPI app | `backend/src/resumeshield/main.py` | Routes, CORS, in-memory result lookup, AgentField gateway readiness. |
| Settings | `backend/src/resumeshield/config.py` | Environment-backed runtime settings. |
| Schemas | `backend/src/resumeshield/schemas.py` | Strict Pydantic domain contracts. |
| Workflow | `backend/src/resumeshield/evaluation_workflow.py` | Step ordering, fallbacks, timeline construction. |
| Security | `backend/src/resumeshield/security/` | Prompt-injection and sensitive-information detection plus sanitization. |
| Scoring | `backend/src/resumeshield/scoring/` | Deterministic scoring and recommendation logic. |
| AgentField nodes | `backend/src/resumeshield/agents/`, `backend/src/resumeshield/agentfield_nodes/` | Agent skills/reasoners and orchestrator integration. |
| Tests | `backend/tests/` | Backend unit and workflow coverage. |
| Scripts | `scripts/` | Local startup, reset, smoke testing, and demo scenario checks. |

## Data Flow

```mermaid
sequenceDiagram
    participant UI as React UI
    participant API as FastAPI
    participant Sec as Security module
    participant Req as Requirement analyst
    participant Ev as Candidate evidence
    participant Score as Scoring module
    participant Plan as Interview planner

    UI->>API: POST /api/evaluations
    API->>Sec: inspect_resume_text(resume_text)
    alt Security risk is high
        Sec-->>API: SecurityAudit(safe_to_continue=false)
        API-->>UI: EvaluationResult(human_review, HIGH_SECURITY_RISK)
    else Security allows continuation
        API->>Req: extract requirements
        API->>Ev: extract candidate evidence
        API->>Score: calculate deterministic score
        API->>Plan: generate interview questions
        API-->>UI: EvaluationResult with evidence, score, security audit, timeline
    end
```

## Trust Boundaries

| Boundary | Risk | Current handling |
| --- | --- | --- |
| Browser to API | User-supplied job and resume text | Pydantic request validation; no auth yet. |
| Resume text to extraction | Prompt injection and sensitive data | Deterministic inspection and sanitization run first. |
| Model-backed reasoners | Hallucinated or malformed structured output | Pydantic schema validation and deterministic fallbacks. |
| AgentField gateway | Agent availability and execution errors | Gateway evaluation is opt-in; default API path uses local orchestration. |
| Local environment | Secrets in `.env` | `.env` ignored; `.env.example` uses empty placeholders. |

## Storage Model

Evaluations are stored in the `_EVALUATIONS` dictionary inside `backend/src/resumeshield/main.py`.

Implications:

- Retrieval works only while the backend process is alive.
- Data is lost on restart.
- No migration, backup, retention, or deletion workflow exists.
- No audit export exists.

## External Integrations

| Integration | Status | Notes |
| --- | --- | --- |
| AgentField control plane | Available locally | Started with Docker by `scripts/start-agentfield-control-plane.ps1`. |
| AgentField agents | Available locally | Started by PowerShell scripts on local ports. |
| Transformers/Hugging Face | Provider class available | Loads `MODEL_NAME` through Transformers when used directly. |
| OpenAI/OpenRouter/LiteLLM | Not implemented as providers | Names are only used by `model_configured` checks in workflow code. |
| Database | Not implemented | Future roadmap item. |
| Queue/cache/object storage | Not implemented | Future roadmap items only if needed. |

## Error Handling

- High-risk security findings return a successful evaluation response with `human_review`.
- Security inspection failure returns `SECURITY_INSPECTION_FAILED`.
- Requirement extraction failure returns `REQUIREMENT_EXTRACTION_FAILED`.
- Candidate evidence and interview planning failures are recoverable and recorded as warnings where possible.
- Unknown evaluation IDs return HTTP 404.
- Request validation errors use FastAPI's default 422 response.

## Deployment Topology

Current local topology:

```mermaid
flowchart LR
    UI[Vite dev server :5173]
    API[Uvicorn/FastAPI :8000]
    AF[AgentField control plane :8080]
    H[Health agent :8001]
    S[Security agent :8002]
    C[Scoring agent :8003]
    E[Evidence agent :8005]
    I[Interview agent :8006]
    O[Orchestrator agent :8007]
    R[Requirement agent :8008]

    UI --> API
    API --> AF
    AF --> H
    AF --> S
    AF --> C
    AF --> E
    AF --> I
    AF --> O
    AF --> R
```

Production deployment is not implemented. See [DEPLOYMENT.md](DEPLOYMENT.md).

## Architectural Trade-Offs

- In-memory storage kept the demo simple but prevents durable audit history.
- Rule-based security checks are predictable and testable but cannot catch every manipulation.
- Deterministic scoring is explainable but needs domain validation before real hiring use.
- AgentField demonstrates multi-agent coordination but increases local operational complexity.
- The frontend hardcoded API URL makes local demos simple but limits deployment flexibility.

## Future Architecture Considerations

- Persistent database for evaluations, reviewer actions, and audit exports.
- Auth/RBAC for reviewers, admins, and maintainers.
- Queue-backed model extraction with retries and dead-letter handling.
- Configurable frontend API base.
- Structured logs, metrics, and traces.
- Provider-specific model health and cost monitoring.
- Expanded prompt-injection benchmark suite.
