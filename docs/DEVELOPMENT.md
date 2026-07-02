# Development Guide

## Local Setup

```powershell
cd backend
uv python install 3.13
uv python pin 3.13
uv sync --dev

cd ..\frontend
npm install

cd ..
Copy-Item backend\.env.example backend\.env
```

## Common Commands

| Task | Command |
| --- | --- |
| Start everything | `.\scripts\start-all.ps1` |
| Reset demo ports first | `.\scripts\start-all.ps1 -ResetFirst` |
| Start AgentField control plane | `.\scripts\start-agentfield-control-plane.ps1` |
| Start workflow agents | `.\scripts\run-agentfield-workflow-agents.ps1` |
| Start backend | `.\scripts\run-backend.ps1` |
| Start frontend | `.\scripts\run-frontend.ps1` |
| Backend tests | `cd backend; uv run pytest` |
| Frontend build | `cd frontend; npm run build` |
| Demo API scenario test | `.\scripts\test-evaluation.ps1` |
| Full smoke check | `.\scripts\pre-demo-check.ps1` |

## Backend

The backend package lives in `backend/src/resumeshield`.

Important modules:

- `main.py`: FastAPI routes.
- `schemas.py`: Pydantic models.
- `evaluation_workflow.py`: orchestration and fallback behavior.
- `security/`: deterministic inspection and sanitization.
- `scoring/`: deterministic score calculation.
- `agents/` and `agentfield_nodes/`: AgentField integration.

Run tests from `backend`:

```powershell
uv run pytest
```

## Frontend

The frontend is a Vite React TypeScript app in `frontend`.

```powershell
npm run dev
npm run build
npm run preview
```

The API base is currently hardcoded in `frontend/src/main.tsx` as `http://127.0.0.1:8000`.

## AgentField

The local demo starts AgentField with Docker:

```powershell
.\scripts\start-agentfield-control-plane.ps1
```

Dashboard:

```text
http://127.0.0.1:8080/ui/dashboard
```

Gateway evaluation is disabled by default for demo reliability. Enable only when intentionally testing gateway execution:

```powershell
$env:AGENTFIELD_ENABLE_GATEWAY_EVALUATION="true"
```

## Debugging

- Check `GET /health` for backend and AgentField status.
- Use `.\scripts\pre-demo-check.ps1` for end-to-end readiness.
- If ports are stale, run `.\scripts\reset-demo.ps1`.
- If Python version mismatches, run `uv python pin 3.13` from `backend`.

## Formatting And Linting

No formatter or linter is currently configured. Keep changes consistent with the existing code style and add tooling before enforcing formatting in CI.
