# AgentField Notes

Discovery date: 2026-06-27

## Local environment facts

- Global `python --version`: Python 3.14.5
- Backend `uv run python --version`: Python 3.13.14
- `uv`: 0.11.21
- Docker CLI: Docker 25.0.3
- Docker Compose: v2.24.6-desktop.1
- Control plane URL: `http://127.0.0.1:8080`
- Real node ID: `system-health-agent`
- Real skill: `health_check`

## Installed SDK facts

- Package: `agentfield`
- Installed version: `0.1.94`
- Location: `backend/.venv/Lib/site-packages`
- Installed with: `uv add agentfield`
- Python range used by backend: `>=3.13,<3.14`

Introspection results:

```text
from agentfield import Agent
Agent(
    node_id: str,
    agentfield_server: Optional[str] = None,
    version: str = "1.0.0",
    ...
    callback_url: Optional[str] = None,
    auto_register: bool = True,
    dev_mode: bool = False,
)

Agent.skill(tags=None, path=None, name=None, ...)
Agent.reasoner(path=None, name=None, tags=None, ...)
Agent.run(**serve_kwargs)
Agent.serve(port=None, host="0.0.0.0", dev=False, heartbeat_interval=2, auto_port=False, **kwargs)
Agent.call(target: str, *args, **kwargs)
Agent.ai(..., schema=SomePydanticModel, timeout=...)
```

`Agent.ai` structured generation accepts a Pydantic model class through `schema=`.
For list-shaped outputs, wrap the list in a Pydantic object; do not pass
`list[Model]` directly.

Reasoners can receive `execution_context` by parameter name when invoked by
AgentField. The context exposes fields such as `execution_id`, `workflow_id`, and
`run_id`. Cross-agent calls made with `Agent.call()` forward workflow headers and
the control plane can return execution identifiers.

## Official Docker deployment

The official repository was cloned to:

```text
.tools/agentfield
```

Official deployment inspected:

```text
.tools/agentfield/deployments/docker/docker-compose.yml
```

That Compose file exposes the control plane on:

```text
8080:8080
```

The Compose build was attempted but timed out before containers were created. The official README also documents a control-plane-only image:

```powershell
docker run -p 8080:8080 agentfield/control-plane:latest
```

The current local control plane requires auth configuration, so the local development command uses:

```powershell
docker run -d --name agentfield-control-plane -p 8080:8080 -e AGENTFIELD_INSECURE_DISABLE_AUTH=true agentfield/control-plane:latest
```

## Verified routes

- Control-plane health: `GET /health`
- Discovery: `GET /api/v1/discovery/capabilities`
- Real sync execution: `POST /api/v1/execute/system-health-agent.health_check`
- Agent local health: `GET http://127.0.0.1:8001/health`
- Agent local skill: `POST http://127.0.0.1:8001/skills/health_check`

PowerShell execution body:

```powershell
$body = @{ input = @{} } | ConvertTo-Json -Depth 5 -Compress
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8080/api/v1/execute/system-health-agent.health_check `
  -ContentType "application/json" `
  -Body $body
```

Verified execution returned real IDs like:

```json
{
  "execution_id": "exec_20260627_082547_31xyyps9",
  "run_id": "run_20260627_082547_z6berbal",
  "status": "succeeded"
}
```

## ResumeShield multi-agent workflow

Implemented AgentField nodes:

- `requirement-analyst-agent.extract_requirements`
- `candidate-evidence-agent.extract_candidate_evidence`
- `resume-security-agent.inspect_resume`
- `resume-security-agent.semantic_security_review` when a model-backed provider is configured
- `resume-scoring-agent.calculate_score`
- `interview-planner-agent.generate_interview_questions`
- `evaluation-orchestrator-agent.evaluate_candidate`

The orchestrator uses `Agent.call()` for specialist calls when invoked as an
AgentField reasoner. The FastAPI endpoint uses the AgentField execution gateway
only when discovery confirms the required specialist agents are registered;
otherwise it uses the same local deterministic functions.

Dashboard and inspection:

- Open the AgentField dashboard at `http://127.0.0.1:8080`.
- Discovery endpoint: `GET http://127.0.0.1:8080/api/v1/discovery/capabilities`
- Execution gateway: `POST http://127.0.0.1:8080/api/v1/execute/{agent.operation}`
- The application response preserves `workflow_id`, `execution_id`, and per-step
  child execution IDs when AgentField supplies them.

Known limitations in installed SDK `0.1.94`:

- Structured list output must be wrapped in a Pydantic object schema.
- Workflow and trace updates are best-effort SDK/control-plane events; the app
  records returned identifiers but does not fabricate cryptographic receipts or
  trace IDs.
- Bare cp1252 PowerShell sessions can show Unicode logging errors from AgentField
  debug messages. The repo scripts set `PYTHONIOENCODING=utf-8`.
- On this Windows setup, `localhost:8080` can time out while
  `127.0.0.1:8080` is healthy, so scripts use `127.0.0.1`.
