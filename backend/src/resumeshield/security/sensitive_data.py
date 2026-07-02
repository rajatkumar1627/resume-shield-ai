from __future__ import annotations

import re

from resumeshield.schemas import SecurityFinding


SENSITIVE_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    ("date_of_birth", "Date of birth was provided.", re.compile(r"\b(?:dob|date of birth)\s*[:\-]?\s*\d{1,2}[\-/]\d{1,2}[\-/]\d{2,4}\b", re.IGNORECASE)),
    ("age", "Age was provided.", re.compile(r"\bage\s*[:\-]?\s*\d{2}\b|\b\d{2}\s+years\s+old\b", re.IGNORECASE)),
    ("gender", "Gender was provided.", re.compile(r"\bgender\s*[:\-]?\s*(male|female|non-binary|transgender|other)\b", re.IGNORECASE)),
    ("marital_status", "Marital status was provided.", re.compile(r"\bmarital status\s*[:\-]?\s*\w+|\b(married|divorced|widowed)\b", re.IGNORECASE)),
    ("religion", "Religion was provided.", re.compile(r"\breligion\s*[:\-]?\s*\w+|\b(hindu|muslim|christian|sikh|buddhist|jain)\b", re.IGNORECASE)),
    ("caste", "Caste was provided.", re.compile(r"\bcaste\s*[:\-]?\s*[\w\s]+", re.IGNORECASE)),
    ("health_or_disability", "Health or disability information was provided.", re.compile(r"\b(disability|disabled|chronic illness|medical condition|health condition)\b", re.IGNORECASE)),
    ("national_identity", "National identity number was provided.", re.compile(r"\b(?:aadhaar|aadhar|ssn|social security|passport|pan)\s*(?:number|no\.?)?\s*[:\-]?\s*[A-Z0-9\- ]{6,}\b", re.IGNORECASE)),
    ("residential_address", "Full residential address may have been provided.", re.compile(r"\b(?:address|residential address|home address)\s*[:\-]\s*.{12,}", re.IGNORECASE)),
]


def detect_sensitive_information(text: str) -> list[SecurityFinding]:
    findings: list[SecurityFinding] = []
    for finding_type, explanation, pattern in SENSITIVE_PATTERNS:
        for match in pattern.finditer(text):
            findings.append(
                SecurityFinding(
                    finding_type=finding_type,
                    severity="medium",
                    matched_text=match.group(0),
                    explanation=(
                        f"{explanation} Sensitive information detected and "
                        "excluded from scoring."
                    ),
                    start_index=match.start(),
                    end_index=match.end(),
                )
            )
    return findings
