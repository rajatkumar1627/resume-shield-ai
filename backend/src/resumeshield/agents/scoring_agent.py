from agentfield import Agent

from resumeshield.config import get_settings
from resumeshield.schemas import (
    CandidateProfile,
    JobRequirements,
    ScoringResult,
    SecurityAudit,
)
from resumeshield.scoring import calculate_score as run_deterministic_score

settings = get_settings()

agent = Agent(
    node_id="resume-scoring-agent",
    agentfield_server=settings.agentfield_control_plane_url,
    dev_mode=True,
    callback_url=f"http://host.docker.internal:{settings.agentfield_scoring_agent_port}",
)


@agent.skill()
async def calculate_score(
    job: JobRequirements,
    candidate: CandidateProfile,
    security_audit: SecurityAudit,
) -> dict:
    result = run_deterministic_score(job, candidate, security_audit)
    return result.model_dump(mode="json")


def calculate_score_sync(
    job: JobRequirements,
    candidate: CandidateProfile,
    security_audit: SecurityAudit,
) -> ScoringResult:
    return run_deterministic_score(job, candidate, security_audit)


if __name__ == "__main__":
    agent.serve(
        host="127.0.0.1",
        port=settings.agentfield_scoring_agent_port,
        dev=False,
    )
