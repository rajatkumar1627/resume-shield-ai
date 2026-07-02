from __future__ import annotations

from agentfield import Agent

from resumeshield.config import get_settings
from resumeshield.evaluation_workflow import (
    generate_interview_questions_mock,
    model_configured,
)
from resumeshield.schemas import (
    CandidateProfile,
    InterviewQuestion,
    InterviewQuestionSet,
    JobRequirements,
    ScoringResult,
)

settings = get_settings()

agent = Agent(
    node_id="interview-planner-agent",
    agentfield_server=settings.agentfield_control_plane_url,
    dev_mode=True,
    callback_url=f"http://host.docker.internal:{settings.agentfield_interview_agent_port}",
)


@agent.reasoner()
async def generate_interview_questions(
    job_requirements: dict,
    candidate_profile: dict,
    score_result: dict,
    allow_mock: bool = False,
) -> list[dict]:
    requirements = JobRequirements.model_validate(job_requirements)
    profile = CandidateProfile.model_validate(candidate_profile)
    scoring = ScoringResult.model_validate(score_result)

    if allow_mock or not model_configured(settings):
        return [
            item.model_dump(mode="json")
            for item in generate_interview_questions_mock(requirements, profile, scoring)
        ]

    result = await agent.ai(
        system=(
            "Generate exactly five interview questions: two technical validation, "
            "one project-depth, one missing-skill, and one behavioural. Each item "
            "must include category, question, reason, related_skill, and "
            "supporting_evidence or null."
        ),
        user=(
            f"Job requirements: {requirements.model_dump_json()}\n"
            f"Candidate profile: {profile.model_dump_json()}\n"
            f"Score result: {scoring.model_dump_json()}"
        ),
        schema=InterviewQuestionSet,
        temperature=0,
        timeout=8,
    )
    questions = InterviewQuestionSet.model_validate(result).questions
    if len(questions) != 5:
        raise ValueError("Interview planner must return exactly five questions.")
    return [item.model_dump(mode="json") for item in questions]


if __name__ == "__main__":
    agent.serve(
        host="127.0.0.1",
        port=settings.agentfield_interview_agent_port,
        dev=False,
    )
