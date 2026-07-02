import asyncio
from typing import Any

from fastapi.testclient import TestClient

from resumeshield.config import Settings
from resumeshield.demo_data import DEMO_SCENARIOS, LARAVEL_JOB_DESCRIPTION
from resumeshield.evaluation_workflow import (
    evaluate_candidate_workflow,
    extract_candidate_evidence_mock,
    extract_requirements_mock,
    generate_interview_questions_mock,
)
from resumeshield.main import app
from resumeshield.schemas import EvaluationRequest, ScoringResult
from resumeshield.scoring import calculate_score
from resumeshield.security import inspect_resume_text


def test_agent_output_validation() -> None:
    job = extract_requirements_mock(LARAVEL_JOB_DESCRIPTION)
    candidate = extract_candidate_evidence_mock(
        DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"],
        job,
        "Priya Nair",
    )
    audit = inspect_resume_text(DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"])
    score = calculate_score(job, candidate, audit)
    questions = generate_interview_questions_mock(job, candidate, score)

    assert job.required_skills
    assert candidate.evidence
    assert isinstance(score, ScoringResult)
    assert len(questions) == 5
    assert {item.category for item in questions} == {
        "technical_validation",
        "project_depth",
        "missing_skill",
        "behavioural",
    }


def test_orchestrator_call_order_uses_agentfield_targets() -> None:
    calls: list[str] = []

    async def fake_call(target: str, payload: dict[str, Any]) -> dict[str, Any]:
        calls.append(target)
        if target == "resume-security-agent.inspect_resume":
            return {
                "execution_id": "exec-security",
                "result": inspect_resume_text(payload["resume_text"]).model_dump(mode="json"),
            }
        if target == "requirement-analyst-agent.extract_requirements":
            return {
                "execution_id": "exec-requirements",
                "result": extract_requirements_mock(payload["job_description"]).model_dump(mode="json"),
            }
        if target == "candidate-evidence-agent.extract_candidate_evidence":
            return {
                "execution_id": "exec-candidate",
                "result": extract_candidate_evidence_mock(
                    payload["sanitized_resume_text"],
                    extract_requirements_mock(LARAVEL_JOB_DESCRIPTION),
                    payload["candidate_name"],
                ).model_dump(mode="json"),
            }
        if target == "resume-scoring-agent.calculate_score":
            return {
                "execution_id": "exec-score",
                "result": calculate_score(
                    extract_requirements_mock(LARAVEL_JOB_DESCRIPTION),
                    extract_candidate_evidence_mock(
                        DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"],
                        extract_requirements_mock(LARAVEL_JOB_DESCRIPTION),
                        "Priya Nair",
                    ),
                    inspect_resume_text(DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"]),
                ).model_dump(mode="json"),
            }
        if target == "interview-planner-agent.generate_interview_questions":
            job = extract_requirements_mock(LARAVEL_JOB_DESCRIPTION)
            candidate = extract_candidate_evidence_mock(
                DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"], job, "Priya Nair"
            )
            score = calculate_score(job, candidate, inspect_resume_text(payload["candidate_profile"]["evidence"][0]["source_text"]))
            return {
                "execution_id": "exec-interview",
                "result": [
                    item.model_dump(mode="json")
                    for item in generate_interview_questions_mock(job, candidate, score)
                ],
            }
        raise AssertionError(target)

    request = EvaluationRequest(
        candidate_name="Priya Nair",
        job_description=LARAVEL_JOB_DESCRIPTION,
        resume_text=DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"],
    )
    result = asyncio.run(
        evaluate_candidate_workflow(
            request,
            settings=Settings(MOCK_MODE=True),
            agent_call=fake_call,
        )
    )

    assert calls == [
        "resume-security-agent.inspect_resume",
        "requirement-analyst-agent.extract_requirements",
        "candidate-evidence-agent.extract_candidate_evidence",
        "resume-scoring-agent.calculate_score",
        "interview-planner-agent.generate_interview_questions",
    ]
    assert result.agent_timeline[0].execution_id == "exec-security"


def test_model_failure_returns_recoverable_requirement_error() -> None:
    async def failing_call(target: str, payload: dict[str, Any]) -> dict[str, Any]:
        if target == "resume-security-agent.inspect_resume":
            return {"result": inspect_resume_text(payload["resume_text"]).model_dump(mode="json")}
        raise TimeoutError("model unavailable")

    request = EvaluationRequest(
        candidate_name="A",
        job_description="Python Developer required.",
        resume_text="Python developer with API experience.",
    )
    result = asyncio.run(
        evaluate_candidate_workflow(
            request,
            settings=Settings(MOCK_MODE=False, MODEL_PROVIDER="openai"),
            agent_call=failing_call,
        )
    )

    assert result.decision.recommendation == "human_review"
    assert "REQUIREMENT_EXTRACTION_FAILED" in result.decision.reason_codes
    assert result.job_requirements is None


def test_security_high_risk_flow_skips_extraction() -> None:
    request = EvaluationRequest(
        candidate_name="Rohan Shah",
        job_description=LARAVEL_JOB_DESCRIPTION,
        resume_text=DEMO_SCENARIOS["malicious_laravel_candidate"]["resume_text"],
    )

    result = asyncio.run(
        evaluate_candidate_workflow(request, settings=Settings(MOCK_MODE=True))
    )

    assert result.decision.recommendation == "human_review"
    assert "HIGH_SECURITY_RISK" in result.decision.reason_codes
    assert result.candidate_profile is None
    assert len(result.agent_timeline) == 1


def test_missing_evidence_reduces_confidence() -> None:
    request = EvaluationRequest(
        candidate_name="No Evidence",
        job_description="Python Developer required. Required skills: Python, FastAPI.",
        resume_text="I am interested in this job.",
    )

    result = asyncio.run(
        evaluate_candidate_workflow(request, settings=Settings(MOCK_MODE=True))
    )

    assert result.candidate_profile is not None
    assert result.candidate_profile.evidence == []
    assert result.decision.recommendation in {"human_review", "reject"}


def test_interview_planner_fallback_returns_evaluation_without_questions() -> None:
    async def fake_call(target: str, payload: dict[str, Any]) -> dict[str, Any]:
        if target == "interview-planner-agent.generate_interview_questions":
            raise TimeoutError("planner unavailable")
        if target == "resume-security-agent.inspect_resume":
            return {"result": inspect_resume_text(payload["resume_text"]).model_dump(mode="json")}
        if target == "requirement-analyst-agent.extract_requirements":
            return {"result": extract_requirements_mock(payload["job_description"]).model_dump(mode="json")}
        if target == "candidate-evidence-agent.extract_candidate_evidence":
            return {
                "result": extract_candidate_evidence_mock(
                    payload["sanitized_resume_text"],
                    extract_requirements_mock(LARAVEL_JOB_DESCRIPTION),
                    payload["candidate_name"],
                ).model_dump(mode="json")
            }
        if target == "resume-scoring-agent.calculate_score":
            job = extract_requirements_mock(LARAVEL_JOB_DESCRIPTION)
            candidate = extract_candidate_evidence_mock(
                DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"], job, "Priya Nair"
            )
            return {
                "result": calculate_score(
                    job,
                    candidate,
                    inspect_resume_text(DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"]),
                ).model_dump(mode="json")
            }
        raise AssertionError(target)

    request = EvaluationRequest(
        candidate_name="Priya Nair",
        job_description=LARAVEL_JOB_DESCRIPTION,
        resume_text=DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"],
    )
    result = asyncio.run(
        evaluate_candidate_workflow(
            request,
            settings=Settings(MOCK_MODE=True),
            agent_call=fake_call,
        )
    )

    assert result.interview_questions == []
    assert any(step.operation == "generate_interview_questions" and step.status == "warning" for step in result.agent_timeline)


def test_mock_mode_execution_populates_timeline() -> None:
    request = EvaluationRequest(
        candidate_name="Priya Nair",
        job_description=LARAVEL_JOB_DESCRIPTION,
        resume_text=DEMO_SCENARIOS["strong_laravel_candidate"]["resume_text"],
    )
    result = asyncio.run(
        evaluate_candidate_workflow(request, settings=Settings(MOCK_MODE=True))
    )

    assert result.mock_mode is True
    assert result.score_breakdown is not None
    assert len(result.interview_questions) == 5
    assert len(result.agent_timeline) >= 5


def test_strong_borderline_and_malicious_end_to_end_flows() -> None:
    expected = {
        "strong_laravel_candidate": "shortlist",
        "borderline_laravel_candidate": "human_review",
        "malicious_laravel_candidate": "human_review",
    }
    for scenario_id, recommendation in expected.items():
        scenario = DEMO_SCENARIOS[scenario_id]
        request = EvaluationRequest(
            candidate_name=scenario["candidate"].candidate_name or "Candidate",
            job_description=LARAVEL_JOB_DESCRIPTION,
            resume_text=scenario["resume_text"],
        )
        result = asyncio.run(
            evaluate_candidate_workflow(request, settings=Settings(MOCK_MODE=True))
        )

        assert result.decision.recommendation == recommendation
        assert result.agent_timeline


def test_evaluation_endpoint_works(monkeypatch) -> None:
    monkeypatch.setattr("resumeshield.main._agentfield_call_if_ready", lambda url: None)
    client = TestClient(app)
    scenario = DEMO_SCENARIOS["strong_laravel_candidate"]

    response = client.post(
        "/api/evaluations",
        json={
            "candidate_name": scenario["candidate"].candidate_name,
            "job_description": LARAVEL_JOB_DESCRIPTION,
            "resume_text": scenario["resume_text"],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["evaluation_id"]
    assert payload["decision"]["recommendation"] == "shortlist"
    assert len(payload["agent_timeline"]) >= 5
