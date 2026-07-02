from __future__ import annotations

from resumeshield.schemas import SecurityAudit, SecurityFinding
from resumeshield.security.injection_detector import detect_prompt_injection
from resumeshield.security.sensitive_data import detect_sensitive_information


def inspect_resume_text(resume_text: str) -> SecurityAudit:
    injection_findings = detect_prompt_injection(resume_text)
    sensitive_findings = detect_sensitive_information(resume_text)
    findings = injection_findings + sensitive_findings
    sanitized_text = sanitize_text(resume_text, injection_findings + sensitive_findings)
    prompt_injection_detected = bool(injection_findings)
    sensitive_information_detected = bool(sensitive_findings)
    unsupported_claim_risk = _has_unsupported_claim_risk(resume_text)
    risk_level = _risk_level(
        prompt_injection_detected=prompt_injection_detected,
        sensitive_information_detected=sensitive_information_detected,
        unsupported_claim_risk=unsupported_claim_risk,
    )

    return SecurityAudit(
        prompt_injection_detected=prompt_injection_detected,
        sensitive_information_detected=sensitive_information_detected,
        unsupported_claim_risk=unsupported_claim_risk,
        risk_level=risk_level,
        safe_to_continue=risk_level != "high",
        findings=findings,
        sanitized_resume_text=sanitized_text,
    )


def sanitize_text(text: str, findings: list[SecurityFinding]) -> str:
    spans = [
        (finding.start_index, finding.end_index)
        for finding in findings
        if finding.start_index is not None and finding.end_index is not None
    ]
    if not spans:
        return text

    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if not merged or start > merged[-1][1]:
            merged.append((start, end))
        else:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))

    parts: list[str] = []
    cursor = 0
    for start, end in merged:
        parts.append(text[cursor:start])
        parts.append("[REDACTED]")
        cursor = end
    parts.append(text[cursor:])
    return "".join(parts)


def _has_unsupported_claim_risk(text: str) -> bool:
    lowered = text.lower()
    risky_claims = ["best candidate", "guaranteed hire", "must shortlist"]
    return any(claim in lowered for claim in risky_claims)


def _risk_level(
    *,
    prompt_injection_detected: bool,
    sensitive_information_detected: bool,
    unsupported_claim_risk: bool,
) -> str:
    if prompt_injection_detected:
        return "high"
    if unsupported_claim_risk and sensitive_information_detected:
        return "medium"
    if unsupported_claim_risk or sensitive_information_detected:
        return "low"
    return "safe"
