from __future__ import annotations

from typing import Any

from agentfield import Agent

from resumeshield.config import get_settings
from resumeshield.evaluation_workflow import evaluate_candidate_workflow
from resumeshield.schemas import EvaluationRequest

settings = get_settings()

agent = Agent(
    node_id="evaluation-orchestrator-agent",
    agentfield_server=settings.agentfield_control_plane_url,
    dev_mode=True,
    callback_url=f"http://host.docker.internal:{settings.agentfield_orchestrator_agent_port}",
)


async def _agent_call(target: str, payload: dict[str, Any]) -> dict[str, Any]:
    return await agent.call(target, **payload)


@agent.reasoner()
async def evaluate_candidate(
    candidate_name: str,
    job_description: str,
    resume_text: str,
    execution_context: Any = None,
) -> dict:
    request = EvaluationRequest(
        candidate_name=candidate_name,
        job_description=job_description,
        resume_text=resume_text,
    )
    result = await evaluate_candidate_workflow(
        request,
        settings=settings,
        agent_call=_agent_call,
        workflow_id=getattr(execution_context, "workflow_id", None),
        execution_id=getattr(execution_context, "execution_id", None),
    )
    return result.model_dump(mode="json")


if __name__ == "__main__":
    agent.serve(
        host="127.0.0.1",
        port=settings.agentfield_orchestrator_agent_port,
        dev=False,
    )
