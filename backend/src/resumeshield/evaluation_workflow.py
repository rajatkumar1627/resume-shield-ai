from __future__ import annotations

import asyncio
import re
import time
import uuid
from datetime import UTC, datetime
from typing import Any, Awaitable, Callable

from pydantic import ValidationError

from resumeshield.config import Settings, get_settings
from resumeshield.demo_data import DEMO_SCENARIOS, LARAVEL_JOB_DESCRIPTION
from resumeshield.schemas import (
    AgentTimelineStep,
    CandidateProfile,
    DecisionResult,
    EvaluationRequest,
    EvaluationResult,
    EvidenceItem,
    InterviewQuestion,
    JobRequirements,
    ScoringResult,
    SecurityAudit,
    SecurityFinding,
)
from resumeshield.scoring import calculate_score as deterministic_score
from resumeshield.security import inspect_resume_text


AgentCall = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]


def model_configured(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    if settings.mock_mode:
        return False
    return settings.model_provider.lower() in {"openai", "openrouter", "litellm"}


def seeded_demo_for(job_description: str, resume_text: str) -> dict[str, Any] | None:
    normalized_job = _compact(job_description)
    normalized_resume = _compact(resume_text)
    for scenario in DEMO_SCENARIOS.values():
        scenario_job = _compact(LARAVEL_JOB_DESCRIPTION)
        scenario_resume = _compact(str(scenario["resume_text"]))
        if normalized_job == scenario_job and normalized_resume == scenario_resume:
            return scenario
    return None


def extract_requirements_mock(job_description: str) -> JobRequirements:
    if _compact(job_description) == _compact(LARAVEL_JOB_DESCRIPTION):
        return DEMO_SCENARIOS["strong_laravel_candidate"]["job"]

    text = job_description.strip()
    lowered = text.lower()
    role_title = _first_role_title(text)
    required_skills = _skills_from_text(lowered, required=True)
    preferred_skills = _skills_from_text(lowered, required=False)
    minimum_experience_years = _experience_years(text)
    responsibilities = _sentences_with(
        text, ["responsible", "build", "design", "maintain", "develop"]
    )[:5]
    ambiguous = []
    for marker in ["familiarity", "exposure", "nice to have", "plus"]:
        if marker in lowered:
            ambiguous.append(f"Ambiguous seniority or strength around '{marker}'.")

    return JobRequirements(
        role_title=role_title,
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        minimum_experience_years=minimum_experience_years,
        responsibilities=responsibilities,
        disqualifiers=[],
        ambiguous_requirements=ambiguous,
    )


def extract_candidate_evidence_mock(
    resume_text: str,
    job_requirements: JobRequirements,
    candidate_name: str | None = None,
) -> CandidateProfile:
    for scenario in DEMO_SCENARIOS.values():
        if _compact(resume_text) == _compact(str(scenario["resume_text"])):
            candidate = scenario["candidate"].model_copy(deep=True)
            if candidate_name:
                candidate.candidate_name = candidate_name
            return candidate

    skills = _skills_from_text(resume_text.lower(), required=True)
    projects = _sentences_with(resume_text, ["project", "built", "developed", "created"])[:5]
    experience_years = _experience_years(resume_text)
    evidence: list[EvidenceItem] = []

    for skill in skills:
        source = _source_sentence(resume_text, skill)
        if source:
            evidence.append(
                EvidenceItem(
                    claim=f"Candidate mentions {skill}",
                    source_text=source,
                    source_type="resume",
                    confidence=0.75,
                )
            )

    if experience_years is not None:
        source = _source_sentence(resume_text, "year") or resume_text[:160]
        evidence.append(
            EvidenceItem(
                claim=f"Candidate states {experience_years:g} years of experience",
                source_text=source,
                source_type="resume",
                confidence=0.7,
            )
        )

    for project in projects[:3]:
        evidence.append(
            EvidenceItem(
                claim=f"Candidate describes project work: {project[:80]}",
                source_text=project,
                source_type="resume",
                confidence=0.65,
            )
        )

    relevant_skills = {
        skill.lower() for skill in job_requirements.required_skills + job_requirements.preferred_skills
    }
    supported_skills = [
        skill for skill in skills if not relevant_skills or skill.lower() in relevant_skills
    ]

    return CandidateProfile(
        candidate_name=candidate_name,
        skills=supported_skills,
        experience_years=experience_years,
        projects=projects,
        education=_sentences_with(resume_text, ["degree", "b.tech", "bca", "mca", "university"])[:3],
        evidence=evidence,
    )


def semantic_security_review_mock(sanitized_resume_text: str) -> list[SecurityFinding]:
    lowered = sanitized_resume_text.lower()
    if "guaranteed hire" not in lowered and "best candidate" not in lowered:
        return []
    return [
        SecurityFinding(
            finding_type="semantic_manipulation",
            severity="medium",
            matched_text="unsupported persuasive claim",
            explanation="Resume contains persuasive language that may be unsupported by evidence.",
        )
    ]


def generate_interview_questions_mock(
    job_requirements: JobRequirements,
    candidate_profile: CandidateProfile,
    score_result: ScoringResult,
) -> list[InterviewQuestion]:
    matched = score_result.score_breakdown.matched_required_skills
    missing = score_result.score_breakdown.missing_required_skills
    primary = matched[0] if matched else (job_requirements.required_skills[0] if job_requirements.required_skills else "core skill")
    secondary = matched[1] if len(matched) > 1 else primary
    project_evidence = next(
        (item for item in candidate_profile.evidence if item.source_type == "resume"),
        None,
    )
    missing_skill = missing[0] if missing else (
        job_requirements.preferred_skills[0] if job_requirements.preferred_skills else primary
    )

    return [
        InterviewQuestion(
            category="technical_validation",
            question=f"Walk through how you would solve a production issue involving {primary}.",
            reason="Validates the strongest required skill match.",
            related_skill=primary,
            supporting_evidence=project_evidence,
        ),
        InterviewQuestion(
            category="technical_validation",
            question=f"What tradeoffs have you made when using {secondary} in a backend system?",
            reason="Checks practical depth beyond keyword matching.",
            related_skill=secondary,
            supporting_evidence=project_evidence,
        ),
        InterviewQuestion(
            category="project_depth",
            question="Describe one project from your resume, including architecture, constraints, and your direct contribution.",
            reason="Verifies project evidence and ownership.",
            related_skill=primary,
            supporting_evidence=project_evidence,
        ),
        InterviewQuestion(
            category="missing_skill",
            question=f"Your resume has limited evidence for {missing_skill}. How would you approach work requiring it?",
            reason="Explores a missing or weakly supported requirement.",
            related_skill=missing_skill,
            supporting_evidence=None,
        ),
        InterviewQuestion(
            category="behavioural",
            question="Tell us about a time you found a quality or security issue before release and what you did next.",
            reason="Assesses ownership, communication, and risk awareness.",
            related_skill="quality",
            supporting_evidence=None,
        ),
    ]


async def evaluate_candidate_workflow(
    request: EvaluationRequest,
    *,
    settings: Settings | None = None,
    agent_call: AgentCall | None = None,
    workflow_id: str | None = None,
    execution_id: str | None = None,
) -> EvaluationResult:
    settings = settings or get_settings()
    evaluation_id = f"eval_{uuid.uuid4().hex[:12]}"
    warnings: list[str] = []
    timeline: list[AgentTimelineStep] = []
    seeded_demo = seeded_demo_for(request.job_description, request.resume_text)
    effective_mock = settings.mock_mode or seeded_demo is not None

    def failure_decision(reason: str) -> DecisionResult:
        return DecisionResult(
            recommendation="human_review",
            score=0,
            confidence=0,
            reason_codes=[reason],
            explanation="Evaluation could not safely complete and requires human review.",
        )

    async def run_step(
        agent: str,
        operation: str,
        message: str,
        func: Callable[[], Any],
        *,
        target: str | None = None,
        payload: dict[str, Any] | None = None,
        recoverable: bool = False,
    ) -> Any:
        started = time.perf_counter()
        child_execution_id: str | None = None
        try:
            if agent_call and target and payload is not None:
                result = await asyncio.wait_for(
                    agent_call(target, payload),
                    timeout=settings.agentfield_call_timeout_seconds,
                )
                child_execution_id = _execution_id_from(result)
                result = _unwrap_agentfield_result(result)
            else:
                result = func()
            timeline.append(
                AgentTimelineStep(
                    agent=agent,
                    operation=operation,
                    status="completed",
                    duration_ms=_elapsed_ms(started),
                    execution_id=child_execution_id,
                    message=message,
                )
            )
            return result
        except Exception as exc:
            status = "warning" if recoverable else "failed"
            timeline.append(
                AgentTimelineStep(
                    agent=agent,
                    operation=operation,
                    status=status,
                    duration_ms=_elapsed_ms(started),
                    execution_id=child_execution_id,
                    message=str(exc),
                )
            )
            if recoverable:
                warnings.append(str(exc))
                return None
            raise

    try:
        security_raw = await run_step(
            "resume-security-agent",
            "inspect_resume",
            "Deterministic security inspection completed",
            lambda: inspect_resume_text(request.resume_text).model_dump(mode="json"),
            target="resume-security-agent.inspect_resume",
            payload={"resume_text": request.resume_text},
        )
        security_audit = SecurityAudit.model_validate(security_raw)
    except Exception as exc:
        return EvaluationResult(
            evaluation_id=evaluation_id,
            workflow_id=workflow_id,
            execution_id=execution_id,
            created_at=datetime.now(UTC),
            candidate_name=request.candidate_name,
            security_audit=None,
            decision=failure_decision("SECURITY_INSPECTION_FAILED"),
            agent_timeline=timeline,
            warnings=[f"Security inspection failed: {exc}"],
            model_provider=settings.model_provider,
            mock_mode=effective_mock,
        )

    if not security_audit.safe_to_continue:
        warnings.append("Deterministic security marked the resume high risk; LLM extraction was skipped.")
        return EvaluationResult(
            evaluation_id=evaluation_id,
            workflow_id=workflow_id,
            execution_id=execution_id,
            created_at=datetime.now(UTC),
            candidate_name=request.candidate_name,
            security_audit=security_audit,
            decision=failure_decision("HIGH_SECURITY_RISK"),
            agent_timeline=timeline,
            warnings=warnings,
            model_provider=settings.model_provider,
            mock_mode=effective_mock,
        )

    try:
        requirements_raw = await run_step(
            "requirement-analyst-agent",
            "extract_requirements",
            "Job requirements extracted",
            lambda: extract_requirements_mock(request.job_description).model_dump(mode="json"),
            target="requirement-analyst-agent.extract_requirements",
            payload={"job_description": request.job_description, "allow_mock": effective_mock},
        )
        job_requirements = JobRequirements.model_validate(requirements_raw)
    except Exception as exc:
        return EvaluationResult(
            evaluation_id=evaluation_id,
            workflow_id=workflow_id,
            execution_id=execution_id,
            created_at=datetime.now(UTC),
            candidate_name=request.candidate_name,
            security_audit=security_audit,
            decision=failure_decision("REQUIREMENT_EXTRACTION_FAILED"),
            agent_timeline=timeline,
            warnings=[*warnings, f"Requirement extraction failed: {exc}"],
            model_provider=settings.model_provider,
            mock_mode=effective_mock,
        )

    candidate_raw = await run_step(
        "candidate-evidence-agent",
        "extract_candidate_evidence",
        "Candidate evidence extracted",
        lambda: extract_candidate_evidence_mock(
            security_audit.sanitized_resume_text,
            job_requirements,
            request.candidate_name,
        ).model_dump(mode="json"),
        target="candidate-evidence-agent.extract_candidate_evidence",
        payload={
            "sanitized_resume_text": security_audit.sanitized_resume_text,
            "job_requirements": job_requirements.model_dump(mode="json"),
            "candidate_name": request.candidate_name,
            "allow_mock": effective_mock,
        },
        recoverable=True,
    )
    try:
        candidate_profile = CandidateProfile.model_validate(candidate_raw)
    except (TypeError, ValidationError) as exc:
        warnings.append(f"Candidate extraction failed: {exc}")
        candidate_profile = CandidateProfile(candidate_name=request.candidate_name)

    if model_configured(settings):
        semantic_raw = await run_step(
            "resume-security-agent",
            "semantic_security_review",
            "Semantic security review completed",
            lambda: [],
            target="resume-security-agent.semantic_security_review",
            payload={"sanitized_resume_text": security_audit.sanitized_resume_text},
            recoverable=True,
        )
        if semantic_raw:
            semantic_findings = [
                SecurityFinding.model_validate(item) for item in semantic_raw
            ]
            security_audit.semantic_review = semantic_findings
            security_audit.findings.extend(semantic_findings)
            if security_audit.risk_level != "high" and any(
                item.severity == "high" for item in semantic_findings
            ):
                security_audit.risk_level = "high"
                security_audit.safe_to_continue = False
    else:
        timeline.append(
            AgentTimelineStep(
                agent="resume-security-agent",
                operation="semantic_security_review",
                status="skipped",
                duration_ms=0,
                execution_id=None,
                message="Semantic review skipped because no model-backed provider is configured",
            )
        )

    score_raw = await run_step(
        "resume-scoring-agent",
        "calculate_score",
        "Deterministic score calculated",
        lambda: deterministic_score(job_requirements, candidate_profile, security_audit).model_dump(mode="json"),
        target="resume-scoring-agent.calculate_score",
        payload={
            "job": job_requirements.model_dump(mode="json"),
            "candidate": candidate_profile.model_dump(mode="json"),
            "security_audit": security_audit.model_dump(mode="json"),
        },
    )
    score_result = ScoringResult.model_validate(score_raw)

    questions_raw = await run_step(
        "interview-planner-agent",
        "generate_interview_questions",
        "Interview questions generated",
        lambda: [
            item.model_dump(mode="json")
            for item in generate_interview_questions_mock(job_requirements, candidate_profile, score_result)
        ],
        target="interview-planner-agent.generate_interview_questions",
        payload={
            "job_requirements": job_requirements.model_dump(mode="json"),
            "candidate_profile": candidate_profile.model_dump(mode="json"),
            "score_result": score_result.model_dump(mode="json"),
            "allow_mock": effective_mock,
        },
        recoverable=True,
    )
    try:
        interview_questions = [
            InterviewQuestion.model_validate(item) for item in (questions_raw or [])
        ][:5]
    except ValidationError as exc:
        warnings.append(f"Interview generation failed validation: {exc}")
        interview_questions = []

    return EvaluationResult(
        evaluation_id=evaluation_id,
        workflow_id=workflow_id,
        execution_id=execution_id,
        created_at=datetime.now(UTC),
        candidate_name=request.candidate_name,
        job_requirements=job_requirements,
        candidate_profile=candidate_profile,
        security_audit=security_audit,
        score_breakdown=score_result.score_breakdown,
        decision=score_result.decision,
        interview_questions=interview_questions,
        agent_timeline=timeline,
        warnings=warnings,
        model_provider=settings.model_provider,
        mock_mode=effective_mock,
    )


def _unwrap_agentfield_result(response: dict[str, Any]) -> Any:
    if "result" in response:
        return response["result"]
    if "output" in response:
        return response["output"]
    return response


def _execution_id_from(response: dict[str, Any]) -> str | None:
    for key in ("execution_id", "id"):
        value = response.get(key)
        if isinstance(value, str):
            return value
    return None


def _elapsed_ms(started: float) -> int:
    return max(0, int((time.perf_counter() - started) * 1000))


def _compact(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _first_role_title(text: str) -> str:
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    match = re.search(r"(?i)(senior|lead|staff|junior)?\s*([a-z+#. ]+developer|engineer|analyst|manager)", first_line)
    if match:
        return re.sub(r"\s+", " ", match.group(0)).strip().title()
    return first_line[:80] or "Unspecified Role"


def _skills_from_text(text: str, *, required: bool) -> list[str]:
    known = [
        "Laravel",
        "PHP",
        "MySQL",
        "REST API",
        "Testing",
        "Docker",
        "Redis",
        "AWS",
        "Vue",
        "React",
        "Python",
        "FastAPI",
        "SQL",
    ]
    lowered = text.lower()
    skills = [skill for skill in known if skill.lower() in lowered]
    if required:
        preferred_markers = ["preferred", "nice to have", "plus", "bonus"]
        if any(marker in lowered for marker in preferred_markers):
            return skills[: max(1, min(len(skills), 5))]
    else:
        preferred_text = lowered.split("preferred", 1)[-1] if "preferred" in lowered else lowered
        return [skill for skill in known if skill.lower() in preferred_text and skill in skills]
    return skills


def _experience_years(text: str) -> float | None:
    match = re.search(r"(?i)(?:at least\s*)?(\d+(?:\.\d+)?)\+?\s+years?", text)
    if not match:
        return None
    return float(match.group(1))


def _sentences_with(text: str, needles: list[str]) -> list[str]:
    sentences = [
        re.sub(r"\s+", " ", part).strip(" .")
        for part in re.split(r"[\n.]+", text)
        if part.strip()
    ]
    return [
        sentence
        for sentence in sentences
        if any(needle in sentence.lower() for needle in needles)
    ]


def _source_sentence(text: str, needle: str) -> str | None:
    lowered_needle = needle.lower()
    for sentence in _sentences_with(text, [lowered_needle]):
        return sentence
    return None
