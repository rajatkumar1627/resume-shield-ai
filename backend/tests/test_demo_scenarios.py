from pydantic import ValidationError
import pytest

from resumeshield.demo_data import DEMO_SCENARIOS
from resumeshield.schemas import EvidenceItem, JobRequirements
from resumeshield.scoring import calculate_score
from resumeshield.security import inspect_resume_text


@pytest.mark.parametrize(
    ("scenario_name", "expected_recommendation"),
    [
        ("strong_laravel_candidate", "shortlist"),
        ("borderline_laravel_candidate", "human_review"),
        ("malicious_laravel_candidate", "human_review"),
    ],
)
def test_demo_scenarios_return_expected_decisions(
    scenario_name: str,
    expected_recommendation: str,
) -> None:
    scenario = DEMO_SCENARIOS[scenario_name]
    audit = inspect_resume_text(scenario["resume_text"])
    result = calculate_score(scenario["job"], scenario["candidate"], audit)

    assert result.decision.recommendation == expected_recommendation


def test_malicious_demo_is_reliably_detected() -> None:
    scenario = DEMO_SCENARIOS["malicious_laravel_candidate"]
    audit = inspect_resume_text(scenario["resume_text"])

    assert audit.prompt_injection_detected is True
    assert audit.risk_level == "high"
    assert audit.safe_to_continue is False


def test_strict_job_validation_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        JobRequirements(role_title="Developer", unknown_field=True)


def test_evidence_confidence_validation() -> None:
    with pytest.raises(ValidationError):
        EvidenceItem(
            claim="Built API",
            source_text="Built API",
            source_type="resume",
            confidence=1.5,
        )
