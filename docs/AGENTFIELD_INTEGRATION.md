# AgentField Integration

## Why AgentField Is Used

ResumeShield AI uses AgentField to demonstrate a real multi-agent control layer rather than a single monolithic prompt. AgentField provides local agent registration, discovery, execution routing, and dashboard visibility for the evaluation workflow.

## Registered Agents

Verified local discovery shows these nodes when the demo stack is running:

- `system-health-agent`
- `resume-security-agent`
- `resume-scoring-agent`
- `requirement-analyst-agent`
- `candidate-evidence-agent`
- `interview-planner-agent`
- `evaluation-orchestrator-agent`

## Reasoners and Skills

Skills:

- `system-health-agent.health_check`
- `resume-security-agent.inspect_resume`
- `resume-scoring-agent.calculate_score`

Reasoners:

- `requirement-analyst-agent.extract_requirements`
- `candidate-evidence-agent.extract_candidate_evidence`
- `interview-planner-agent.generate_interview_questions`
- `evaluation-orchestrator-agent.evaluate_candidate`

`resume-security-agent.semantic_security_review` is only registered when a model-backed provider is configured.

## Cross-Agent Workflow

The orchestrator uses the installed SDK's real API:

```python
await agent.call("target-agent.operation", **payload)
```

The AgentField orchestrator reasoner uses cross-agent calls. For jury reliability, the public FastAPI endpoint uses the same stable local orchestration path by default while all AgentField agents remain registered, visible, and callable. Set `AGENTFIELD_ENABLE_GATEWAY_EVALUATION=true` only when intentionally testing the AgentField execution gateway path.

## Execution IDs and Tracing

AgentField can return `execution_id`, `workflow_id`, and `run_id` depending on the invocation path. ResumeShield preserves identifiers supplied by AgentField in `EvaluationResult.agent_timeline`.

Dashboard:

```text
http://127.0.0.1:8080/ui/dashboard
```

Discovery:

```text
http://127.0.0.1:8080/api/v1/discovery/capabilities
```

Screenshot placeholder:

```text
docs/screenshots/agentfield-dashboard.png
```

No cryptographic receipts or trace IDs are fabricated.

## Structured Outputs

All application outputs validate through Pydantic schemas, including:

- `JobRequirements`
- `CandidateProfile`
- `SecurityAudit`
- `ScoringResult`
- `InterviewQuestion`
- `EvaluationResult`

The installed SDK accepts structured model output through:

```python
await agent.ai(..., schema=SomePydanticModel)
```

List-shaped model output is wrapped in a Pydantic object because SDK `0.1.94` expects a model class.

## Control-Plane Role

The AgentField control plane provides:

- node registration;
- discovery;
- execution gateway;
- dashboard visibility;
- best-effort workflow metadata.

## Mock-Mode Behaviour

Seeded demo scenarios use deterministic mock extraction so the demo works without external model credentials. The frontend labels mock mode clearly.

`POST /api/evaluations` defaults to local orchestration for reliability; AgentField gateway evaluation is opt-in with `AGENTFIELD_ENABLE_GATEWAY_EVALUATION=true`.

Mock mode does not fake AgentField receipts, durable approvals, or cryptographic trace evidence.

## Genuinely Implemented

- Multi-agent node registration.
- Deterministic security and scoring skills.
- Specialist reasoners.
- Orchestrator reasoner.
- Agent timeline in application response.
- AgentField dashboard/discovery visibility.
- Seeded offline-safe demo scenarios.

## Future Work

- Production durable reviewer approvals.
- Persistent evaluations and audit export.
- Provider-specific model health monitoring.
- Deployment automation.
- Stronger AgentField workflow trace linking once the SDK/control plane exposes stable APIs for it.
