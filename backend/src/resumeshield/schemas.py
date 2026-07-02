from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AgentFieldHealth(StrictBaseModel):
    connected: bool
    control_plane_url: str
    agent_registered: bool
    agent_id: str
    execution_endpoint: str | None = None
    error: str | None = None


class HealthResponse(StrictBaseModel):
    status: Literal["healthy", "degraded"] = "healthy"
    service: str = "ResumeShield AI"
    backend: Literal["healthy"] = "healthy"
    agentfield: AgentFieldHealth
    agentfield_connected: bool
    mock_mode: bool
    timestamp: datetime


class JobInput(StrictBaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    required_skills: list[str] = Field(default_factory=list)


class ResumeInput(StrictBaseModel):
    text: str = Field(min_length=1)
    candidate_name: str | None = None


class EvaluationRequest(StrictBaseModel):
    candidate_name: str = Field(min_length=1)
    job_description: str = Field(min_length=1)
    resume_text: str = Field(min_length=1)


class ErrorResponse(StrictBaseModel):
    error: str
    detail: str | None = None


class JobRequirements(StrictBaseModel):
    role_title: str = Field(min_length=1)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    minimum_experience_years: float | None = Field(default=None, ge=0)
    responsibilities: list[str] = Field(default_factory=list)
    disqualifiers: list[str] = Field(default_factory=list)
    ambiguous_requirements: list[str] = Field(default_factory=list)


class EvidenceItem(StrictBaseModel):
    claim: str = Field(min_length=1)
    source_text: str = Field(min_length=1)
    source_type: Literal["resume", "job_description"]
    confidence: float = Field(ge=0, le=1)


class CandidateProfile(StrictBaseModel):
    candidate_name: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience_years: float | None = Field(default=None, ge=0)
    projects: list[str] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)


class SecurityFinding(StrictBaseModel):
    finding_type: str = Field(min_length=1)
    severity: Literal["low", "medium", "high"]
    matched_text: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    start_index: int | None = Field(default=None, ge=0)
    end_index: int | None = Field(default=None, ge=0)


class SecurityAudit(StrictBaseModel):
    prompt_injection_detected: bool
    sensitive_information_detected: bool
    unsupported_claim_risk: bool
    risk_level: Literal["safe", "low", "medium", "high"]
    safe_to_continue: bool
    findings: list[SecurityFinding] = Field(default_factory=list)
    sanitized_resume_text: str
    semantic_review: list[SecurityFinding] = Field(default_factory=list)


class ScoreBreakdown(StrictBaseModel):
    required_skill_score: float = Field(ge=0, le=50)
    experience_score: float = Field(ge=0, le=25)
    project_evidence_score: float = Field(ge=0, le=15)
    preferred_skill_score: float = Field(ge=0, le=10)
    education_score: float = Field(default=0, ge=0, le=0)
    total_score: float = Field(ge=0, le=100)
    matched_required_skills: list[str] = Field(default_factory=list)
    missing_required_skills: list[str] = Field(default_factory=list)
    matched_preferred_skills: list[str] = Field(default_factory=list)


class DecisionResult(StrictBaseModel):
    recommendation: Literal["shortlist", "human_review", "reject"]
    score: float = Field(ge=0, le=100)
    confidence: float = Field(ge=0, le=1)
    reason_codes: list[str] = Field(default_factory=list)
    explanation: str = Field(min_length=1)


class ScoringResult(StrictBaseModel):
    score_breakdown: ScoreBreakdown
    decision: DecisionResult


class InterviewQuestion(StrictBaseModel):
    category: Literal[
        "technical_validation",
        "project_depth",
        "missing_skill",
        "behavioural",
    ]
    question: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    related_skill: str | None = None
    supporting_evidence: EvidenceItem | None = None


class InterviewQuestionSet(StrictBaseModel):
    questions: list[InterviewQuestion] = Field(min_length=5, max_length=5)


class AgentTimelineStep(StrictBaseModel):
    agent: str = Field(min_length=1)
    operation: str = Field(min_length=1)
    status: Literal["completed", "failed", "skipped", "warning"]
    duration_ms: int = Field(ge=0)
    execution_id: str | None = None
    message: str = Field(min_length=1)


class EvaluationResult(StrictBaseModel):
    evaluation_id: str
    workflow_id: str | None = None
    execution_id: str | None = None
    created_at: datetime
    candidate_name: str
    job_requirements: JobRequirements | None = None
    candidate_profile: CandidateProfile | None = None
    security_audit: SecurityAudit | None = None
    score_breakdown: ScoreBreakdown | None = None
    decision: DecisionResult
    interview_questions: list[InterviewQuestion] = Field(default_factory=list)
    agent_timeline: list[AgentTimelineStep] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    model_provider: str
    mock_mode: bool
