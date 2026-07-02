# ResumeShield AI Case Study

## Problem Context

AI-assisted resume evaluation systems process candidate-controlled text. That creates two practical risks: resumes can contain instructions aimed at the evaluator, and model-generated recommendations can appear authoritative without evidence.

ResumeShield AI explores a safer prototype workflow where security checks, evidence extraction, and deterministic scoring are separated.

## Constraints

- Local hackathon/demo environment.
- AgentField control-plane integration required for the agent workflow.
- Seeded scenarios needed to work without external model credentials.
- Results had to be explainable to non-technical reviewers.
- No production database, auth system, or deployment platform was available in the codebase.

## Design Approach

The workflow puts deterministic inspection before model-backed processing:

1. Validate the request.
2. Detect prompt injection and sensitive information.
3. Skip extraction for high-risk input.
4. Extract requirements and candidate evidence.
5. Score with deterministic Python code.
6. Generate interview questions for human validation.
7. Return an auditable response.

## Architecture Decisions

| Decision | Evidence | Trade-off |
| --- | --- | --- |
| FastAPI backend | `backend/src/resumeshield/main.py` | Quick API development and generated validation errors, but no production server config yet. |
| Strict Pydantic schemas | `backend/src/resumeshield/schemas.py` | Strong contracts, but schema changes require careful frontend/API updates. |
| Deterministic security first | `backend/src/resumeshield/security/` | Reliable known-pattern handling, but rule-based detection is incomplete by nature. |
| Deterministic scoring | `backend/src/resumeshield/scoring/deterministic_scorer.py` | Auditable scores, but scoring weights need validation before real hiring use. |
| AgentField node separation | `backend/src/resumeshield/agents/`, `backend/src/resumeshield/agentfield_nodes/` | Demonstrates multi-agent architecture, but adds local process/control-plane complexity. |
| In-memory storage | `backend/src/resumeshield/main.py` | Simple for demo, unsuitable for production history or audit retention. |

## Engineering Challenges

- Keeping malicious resumes from influencing extraction or scoring.
- Showing useful AI workflow output without pretending the system is production-safe.
- Supporting AgentField visibility while preserving a reliable local demo path.
- Returning partial human-review results when downstream extraction fails.
- Making seeded scenarios deterministic enough for repeatable demonstrations.

## Security Considerations

Implemented:

- Prompt-injection pattern detection.
- Sensitive-information detection and redaction.
- High-risk fail-closed behavior.
- Deterministic scoring outside LLM output.
- Strict domain schemas.

Not implemented:

- Authentication.
- Authorization.
- Rate limiting.
- Durable audit log.
- Compliance controls for real hiring data.

## Testing Strategy

Backend tests cover:

- Prompt-injection detection.
- Sensitive-information detection.
- Scoring boundaries and aliases.
- Health behavior.
- Model provider validation.
- Agent workflow order and failure handling.
- Seeded strong, borderline, and malicious scenarios.

Frontend testing is currently limited to TypeScript and production build checks.

## Skills Demonstrated

| Capability | Repository evidence |
| --- | --- |
| Backend engineering | FastAPI routes, Pydantic schemas, workflow orchestration. |
| Frontend engineering | React TypeScript dashboard with validation and result states. |
| API design | Structured `/api/evaluations` request/response flow. |
| Security engineering | Security-first workflow and prompt-injection tests. |
| AI integration | AgentField reasoners and optional model-backed structured outputs. |
| Agentic workflow design | Separate specialist agents and orchestrator. |
| Testing | Pytest coverage for core backend behavior. |
| DevOps readiness | PowerShell startup, reset, and smoke-test scripts. |
| Product thinking | Human-review recommendations for risk and uncertainty. |
| Documentation | Architecture, API, development, deployment, security, and roadmap docs. |

## Interview Discussion Points

- Why deterministic scoring was separated from LLM extraction.
- How high-risk prompt injection changes the control flow.
- How AgentField gateway mode differs from the stable local orchestration path.
- What would be required to add durable audit exports.
- Where false positives and false negatives can occur in rule-based security detection.
- How to add auth, RBAC, and rate limiting.
- How to make frontend API base configuration deployment-friendly.
- What scaling bottlenecks appear when model-backed extraction is enabled.
- How to test prompt-injection defenses beyond the current seeded cases.
- What costs and latency risks external model providers introduce.

## Current Limitations

The project remains a prototype. It is valuable as a demonstration of secure AI workflow thinking, not as a deployable hiring decision system.
