# Contributing

Thanks for considering a contribution to ResumeShield AI. This repository is currently a prototype, so contributions should preserve the project goal: transparent, evidence-backed, security-aware AI-assisted resume evaluation.

## Development Setup

```powershell
cd backend
uv python install 3.13
uv python pin 3.13
uv sync --dev

cd ..\frontend
npm install
```

Copy the safe backend environment template:

```powershell
Copy-Item backend\.env.example backend\.env
```

Run the local stack:

```powershell
.\scripts\start-all.ps1
```

## Common Checks

```powershell
cd backend
uv run pytest
```

```powershell
cd frontend
npm run build
```

```powershell
.\scripts\test-evaluation.ps1
```

## Branch Naming

Use short, descriptive branch names:

- `feature/evidence-export`
- `fix/security-finding-redaction`
- `docs/api-examples`
- `test/scoring-boundaries`

## Commit Style

Use clear imperative commits. Conventional Commit prefixes are welcome:

- `feat: add audit export endpoint`
- `fix: handle missing AgentField discovery payload`
- `docs: document gateway evaluation mode`
- `test: cover sensitive data redaction`

## Coding Standards

- Keep security inspection before any model-backed processing.
- Do not let LLM output directly determine numerical scores.
- Validate structured inputs and outputs with Pydantic models.
- Keep frontend copy honest about prototype limitations.
- Avoid committing generated files, logs, local environments, or model artifacts.
- Do not add dependencies without a concrete reason.

## Pull Request Process

Include:

- Summary of the change.
- Related issue, if any.
- Testing performed.
- Screenshots for UI changes.
- Security impact, especially for resume processing, model calls, or secrets.
- Documentation updates for user-visible behavior.

## Issue Process

Before opening an issue, search existing issues. Include reproduction steps, environment details, logs where useful, and whether AgentField gateway evaluation was enabled.

## Security Reports

Do not open public issues for vulnerabilities, leaked credentials, or prompt-injection bypasses with exploit details. Follow [SECURITY.md](SECURITY.md).

## Conduct

All contributors are expected to follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
