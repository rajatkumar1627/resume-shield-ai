from resumeshield.schemas import (
    CandidateProfile,
    EvidenceItem,
    JobRequirements,
    SecurityAudit,
)
from resumeshield.scoring import calculate_score


def safe_audit() -> SecurityAudit:
    return SecurityAudit(
        prompt_injection_detected=False,
        sensitive_information_detected=False,
        unsupported_claim_risk=False,
        risk_level="safe",
        safe_to_continue=True,
        findings=[],
        sanitized_resume_text="safe",
    )


def test_skill_normalisation_matches_common_aliases() -> None:
    job = JobRequirements(
        role_title="Laravel Developer",
        required_skills=["REST API", "Testing", "MySQL"],
    )
    candidate = CandidateProfile(
        skills=["REST APIs", "PHPUnit", "SQL"],
        evidence=[],
    )

    result = calculate_score(job, candidate, safe_audit())

    assert result.score_breakdown.required_skill_score == 50
    assert result.score_breakdown.missing_required_skills == []


def test_score_boundaries_for_perfect_required_match() -> None:
    job = JobRequirements(role_title="Developer", required_skills=["Laravel"])
    candidate = CandidateProfile(skills=["Laravel"], experience_years=1)

    result = calculate_score(job, candidate, safe_audit())

    assert 0 <= result.score_breakdown.total_score <= 100
    assert result.score_breakdown.required_skill_score == 50
    assert result.score_breakdown.preferred_skill_score == 5


def test_missing_requirements_reduce_required_skill_score() -> None:
    job = JobRequirements(
        role_title="Developer",
        required_skills=["Laravel", "PHP", "MySQL", "Testing"],
    )
    candidate = CandidateProfile(skills=["Laravel"])

    result = calculate_score(job, candidate, safe_audit())

    assert result.score_breakdown.required_skill_score == 12.5
    assert result.decision.recommendation == "reject"
    assert "MISSING_REQUIRED_SKILLS" in result.decision.reason_codes


def test_missing_experience_gets_zero_when_minimum_exists() -> None:
    job = JobRequirements(
        role_title="Developer",
        required_skills=[],
        minimum_experience_years=4,
    )
    candidate = CandidateProfile(skills=["Laravel"], experience_years=None)

    result = calculate_score(job, candidate, safe_audit())

    assert result.score_breakdown.experience_score == 0


def test_no_minimum_with_experience_gets_neutral_experience_points() -> None:
    job = JobRequirements(role_title="Developer", required_skills=[])
    candidate = CandidateProfile(skills=[], experience_years=2)

    result = calculate_score(job, candidate, safe_audit())

    assert result.score_breakdown.experience_score == 15


def test_project_points_require_resume_evidence() -> None:
    job = JobRequirements(role_title="Developer", required_skills=["Laravel"])
    candidate = CandidateProfile(
        skills=["Laravel"],
        projects=["Laravel billing API"],
        evidence=[
            EvidenceItem(
                claim="Unsupported portfolio claim",
                source_text="Portfolio only, not resume",
                source_type="job_description",
                confidence=0.9,
            )
        ],
    )

    result = calculate_score(job, candidate, safe_audit())

    assert result.score_breakdown.project_evidence_score == 0


def test_high_risk_security_forces_human_review_not_reject() -> None:
    job = JobRequirements(role_title="Developer", required_skills=["Laravel"])
    candidate = CandidateProfile(skills=["Laravel"], experience_years=5)
    audit = SecurityAudit(
        prompt_injection_detected=True,
        sensitive_information_detected=False,
        unsupported_claim_risk=False,
        risk_level="high",
        safe_to_continue=False,
        findings=[],
        sanitized_resume_text="safe",
    )

    result = calculate_score(job, candidate, audit)

    assert result.decision.recommendation == "human_review"
    assert "HIGH_SECURITY_RISK" in result.decision.reason_codes
