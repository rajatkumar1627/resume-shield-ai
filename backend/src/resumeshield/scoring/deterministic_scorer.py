from __future__ import annotations

import re

from resumeshield.schemas import (
    CandidateProfile,
    DecisionResult,
    JobRequirements,
    ScoreBreakdown,
    ScoringResult,
    SecurityAudit,
)


SKILL_ALIASES = {
    "laravel": {"laravel"},
    "php": {"php"},
    "mysql": {"mysql", "sql"},
    "rest api": {"rest api", "rest apis", "rest", "apis", "api"},
    "vue": {"vue", "vue.js", "vuejs"},
    "react": {"react", "react.js", "reactjs"},
    "docker": {"docker", "containers", "containerization"},
    "testing": {"testing", "unit testing", "phpunit", "tests"},
    "redis": {"redis"},
    "aws": {"aws", "amazon web services"},
}


def calculate_score(
    job: JobRequirements,
    candidate: CandidateProfile,
    security_audit: SecurityAudit,
) -> ScoringResult:
    candidate_skill_set = {_normalize_skill(skill) for skill in candidate.skills}
    required_skills = [_normalize_skill(skill) for skill in job.required_skills]
    preferred_skills = [_normalize_skill(skill) for skill in job.preferred_skills]

    matched_required = _match_skills(required_skills, candidate_skill_set)
    missing_required = [
        skill for skill in required_skills if skill not in set(matched_required)
    ]
    matched_preferred = _match_skills(preferred_skills, candidate_skill_set)

    required_skill_score = _ratio_score(len(matched_required), len(required_skills), 50)
    experience_score = _experience_score(
        minimum_experience_years=job.minimum_experience_years,
        candidate_experience_years=candidate.experience_years,
    )
    project_evidence_score = _project_evidence_score(job, candidate)
    preferred_skill_score = _preferred_skill_score(
        matched_count=len(matched_preferred),
        total_count=len(preferred_skills),
    )
    total_score = round(
        required_skill_score
        + experience_score
        + project_evidence_score
        + preferred_skill_score,
        2,
    )

    breakdown = ScoreBreakdown(
        required_skill_score=required_skill_score,
        experience_score=experience_score,
        project_evidence_score=project_evidence_score,
        preferred_skill_score=preferred_skill_score,
        education_score=0,
        total_score=total_score,
        matched_required_skills=matched_required,
        missing_required_skills=missing_required,
        matched_preferred_skills=matched_preferred,
    )
    confidence = _confidence(candidate, breakdown, security_audit)
    decision = _decision_result(
        breakdown=breakdown,
        confidence=confidence,
        security_audit=security_audit,
    )

    return ScoringResult(score_breakdown=breakdown, decision=decision)


def _normalize_skill(skill: str) -> str:
    text = re.sub(r"[^a-z0-9+#.]+", " ", skill.lower()).strip()
    text = re.sub(r"\s+", " ", text)
    for canonical, aliases in SKILL_ALIASES.items():
        if text in aliases:
            return canonical
    return text


def _match_skills(required: list[str], candidate_skill_set: set[str]) -> list[str]:
    return [skill for skill in required if skill in candidate_skill_set]


def _ratio_score(matched_count: int, total_count: int, max_points: float) -> float:
    if total_count == 0:
        return max_points
    return round((matched_count / total_count) * max_points, 2)


def _experience_score(
    *,
    minimum_experience_years: float | None,
    candidate_experience_years: float | None,
) -> float:
    if minimum_experience_years is None:
        return 15 if candidate_experience_years is not None else 0
    if candidate_experience_years is None:
        return 0
    if candidate_experience_years >= minimum_experience_years:
        return 25
    if minimum_experience_years == 0:
        return 25
    return round((candidate_experience_years / minimum_experience_years) * 25, 2)


def _project_evidence_score(
    job: JobRequirements,
    candidate: CandidateProfile,
) -> float:
    if not candidate.projects:
        return 0

    relevant_evidence_count = 0
    project_texts = [_normalize_text(project) for project in candidate.projects]
    relevant_terms = {
        *[_normalize_skill(skill) for skill in job.required_skills],
        *[_normalize_skill(skill) for skill in job.preferred_skills],
        *[_normalize_text(responsibility) for responsibility in job.responsibilities],
    }

    for evidence in candidate.evidence:
        if evidence.source_type != "resume" or evidence.confidence < 0.5:
            continue
        evidence_text = _normalize_text(f"{evidence.claim} {evidence.source_text}")
        if not any(project in evidence_text for project in project_texts):
            continue
        if any(term and term in evidence_text for term in relevant_terms):
            relevant_evidence_count += 1

    return round(min(relevant_evidence_count, 3) / 3 * 15, 2)


def _preferred_skill_score(matched_count: int, total_count: int) -> float:
    if total_count == 0:
        return 5
    return _ratio_score(matched_count, total_count, 10)


def _confidence(
    candidate: CandidateProfile,
    breakdown: ScoreBreakdown,
    security_audit: SecurityAudit,
) -> float:
    evidence_count = len([item for item in candidate.evidence if item.confidence >= 0.5])
    evidence_factor = min(evidence_count / 4, 1)
    required_factor = (
        len(breakdown.matched_required_skills)
        / (
            len(breakdown.matched_required_skills)
            + len(breakdown.missing_required_skills)
        )
        if breakdown.matched_required_skills or breakdown.missing_required_skills
        else 1
    )
    security_factor = 0.55 if security_audit.risk_level == "high" else 1
    confidence = (0.35 + 0.4 * evidence_factor + 0.25 * required_factor) * security_factor
    return round(min(confidence, 1), 2)


def _decision_result(
    *,
    breakdown: ScoreBreakdown,
    confidence: float,
    security_audit: SecurityAudit,
) -> DecisionResult:
    reason_codes: list[str] = []
    if security_audit.risk_level == "high":
        recommendation = "human_review"
        reason_codes.append("HIGH_SECURITY_RISK")
    elif breakdown.total_score >= 75 and confidence >= 0.75:
        recommendation = "shortlist"
        reason_codes.append("STRONG_MATCH")
    elif breakdown.total_score >= 45:
        recommendation = "human_review"
        reason_codes.append("BORDERLINE_MATCH")
    else:
        recommendation = "reject"
        reason_codes.append("LOW_MATCH_SCORE")

    if breakdown.missing_required_skills:
        reason_codes.append("MISSING_REQUIRED_SKILLS")
    if security_audit.sensitive_information_detected:
        reason_codes.append("SENSITIVE_INFO_EXCLUDED")

    return DecisionResult(
        recommendation=recommendation,
        score=breakdown.total_score,
        confidence=confidence,
        reason_codes=reason_codes,
        explanation=_explanation(recommendation, breakdown, security_audit),
    )


def _explanation(
    recommendation: str,
    breakdown: ScoreBreakdown,
    security_audit: SecurityAudit,
) -> str:
    if security_audit.risk_level == "high":
        return (
            "Security review required because the resume contains high-risk "
            "prompt-injection indicators. Candidate was not automatically rejected."
        )
    if recommendation == "shortlist":
        return "Candidate strongly matches required skills with supporting evidence."
    if recommendation == "human_review":
        return "Candidate has partial fit or moderate uncertainty and needs review."
    return "Candidate does not meet enough required criteria for this role."


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9+#.]+", " ", value.lower())).strip()
