# Roadmap

This roadmap separates implemented functionality from future work. It does not imply production readiness.

## Completed

- [x] FastAPI evaluation API.
- [x] React demo interface.
- [x] Deterministic prompt-injection detection.
- [x] Sensitive-information detection and redaction.
- [x] Deterministic scoring engine.
- [x] Seeded strong, borderline, and malicious demo scenarios.
- [x] AgentField node registration and local control-plane visibility.
- [x] Backend tests for health, security, scoring, schemas, model provider, and workflow behavior.
- [x] Startup, reset, pre-demo, and scenario-test scripts.

## Reliability

- [ ] Persist evaluations outside process memory.
- [ ] Add idempotent evaluation retrieval across restarts.
- [ ] Add request size limits and timeout policy documentation.
- [ ] Add structured application logging.

## Security

- [ ] Select and apply an open-source license.
- [ ] Add authentication and authorization.
- [ ] Add rate limiting.
- [ ] Expand prompt-injection test corpus.
- [ ] Add dependency vulnerability scanning in CI.
- [ ] Define private vulnerability reporting contact.

## Performance

- [ ] Benchmark deterministic security and scoring on larger resume inputs.
- [ ] Add queue/worker separation for long-running model-backed extraction.
- [ ] Add provider-specific timeout, retry, and circuit-breaker policy.

## Developer Experience

- [ ] Add linting and formatting tools.
- [ ] Add frontend tests.
- [ ] Add configurable frontend API base.
- [ ] Add complete Dockerfile and compose setup for the app stack.
- [ ] Add release automation after the first stable version.

## Product Features

- [ ] Durable reviewer approvals.
- [ ] Audit export.
- [ ] Candidate/job history.
- [ ] Configurable scoring weights.
- [ ] Admin view for model/provider health.
- [ ] Screenshot and video walkthrough assets.

## Documentation

- [ ] Add screenshots.
- [ ] Add public demo URL if deployed.
- [ ] Add maintainer profile links.
- [ ] Add first-release notes.
