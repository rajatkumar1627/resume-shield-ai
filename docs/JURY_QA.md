# Jury Q&A

## Why multiple agents?

The workflow separates security, requirement analysis, evidence extraction, deterministic scoring, and interview planning. That separation makes failures easier to isolate and prevents one prompt from controlling the entire decision.

## Why AgentField?

AgentField gives us a local control plane for registering nodes, discovering capabilities, routing cross-agent calls, and showing operational workflow evidence in a dashboard.

## Why not one prompt?

One prompt is easier to attack and harder to audit. ResumeShield keeps security inspection and scoring deterministic, then uses structured outputs for parts that can benefit from model assistance.

## How is prompt injection handled?

Deterministic rules inspect resume text before model-backed processing. Suspicious spans are sanitized, high-risk findings cannot be downgraded, and malicious scenarios fail closed into human review.

## Why is scoring deterministic?

Hiring scores need repeatability and explainability. The LLM can extract structured evidence, but it does not directly set the numerical score.

## How are hallucinations controlled?

Candidate claims must reference exact `EvidenceItem` source text. Unsupported or unclear experience is null or low confidence.

## How do you prevent bias?

Sensitive information is detected and excluded from scoring. The system does not infer sensitive attributes and routes uncertain cases to human review.

## Why does high security risk cause review rather than rejection?

A malicious-looking document is a risk signal, not proof the person is unqualified. The system protects the workflow while keeping humans in the final decision loop.

## How would this scale?

Run the agents as services, persist evaluations, add queueing, use durable reviewer approvals, and monitor model/provider health.

## What remains for production readiness?

Authentication, persistence, audit export, deployment automation, privacy review, stronger model monitoring, and formal validation against broader resume/job datasets.

## What happens when the model API fails?

Seeded demos continue in mock mode. Non-demo model failures return recoverable human-review errors rather than hanging or inventing evidence.

## What exactly did AgentField contribute?

AgentField provided node registration, discovery, execution routing, a dashboard, and workflow metadata surfaces. ResumeShield preserves real identifiers when supplied and does not fake trace evidence.
