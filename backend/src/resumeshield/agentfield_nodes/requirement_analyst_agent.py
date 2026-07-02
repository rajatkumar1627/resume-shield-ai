from __future__ import annotations

from agentfield import Agent

from resumeshield.config import get_settings
from resumeshield.evaluation_workflow import extract_requirements_mock, model_configured
from resumeshield.schemas import JobRequirements

settings = get_settings()

agent = Agent(
    node_id="requirement-analyst-agent",
    agentfield_server=settings.agentfield_control_plane_url,
    dev_mode=True,
    callback_url=f"http://host.docker.internal:{settings.agentfield_requirement_agent_port}",
)


@agent.reasoner()
async def extract_requirements(job_description: str, allow_mock: bool = False) -> dict:
    if allow_mock or not model_configured(settings):
        return extract_requirements_mock(job_description).model_dump(mode="json")

    result = await agent.ai(
        system=(
            "Extract only job-related criteria stated or strongly implied by the "
            "job description. Separate required and preferred skills. Do not "
            "invent mandatory requirements. Put unclear criteria in "
            "ambiguous_requirements."
        ),
        user=job_description,
        schema=JobRequirements,
        temperature=0,
        timeout=8,
    )
    return JobRequirements.model_validate(result).model_dump(mode="json")


if __name__ == "__main__":
    agent.serve(
        host="127.0.0.1",
        port=settings.agentfield_requirement_agent_port,
        dev=False,
    )
