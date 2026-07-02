# Deployment Guide

ResumeShield AI is currently optimized for local demo use. This guide describes realistic deployment considerations rather than claiming a production-ready path.

## Current Deployment Support

Available:

- Local FastAPI backend via Uvicorn.
- Local Vite development server.
- Local AgentField control plane via Docker.
- Local AgentField agent processes via PowerShell scripts.

Not implemented:

- Production Dockerfile for the full app.
- Persistent database.
- Authentication and authorization.
- Secret-management integration.
- Reverse proxy configuration.
- Production logging/metrics/tracing.
- Automated migrations.

## Production Prerequisites

Before deploying for real users, add:

- Auth and role-based access control.
- Durable database for evaluations and audit history.
- Secret storage outside `.env` files.
- HTTPS termination.
- Request size limits and rate limiting.
- Structured logging and monitoring.
- Data retention and deletion policy.
- Backup and restore process.
- Dependency and container scanning.

## Local Build

Backend tests:

```powershell
cd backend
uv run pytest
```

Frontend production build:

```powershell
cd frontend
npm run build
```

## Environment Configuration

Start from:

```text
backend/.env.example
```

Never deploy with real secrets committed to source control. Do not expose the local AgentField control plane with insecure auth disabled.

## Candidate Deployment Topologies

### Single VPS

Possible after adding a process manager and reverse proxy:

- FastAPI backend served by Uvicorn or Gunicorn/Uvicorn workers.
- Static frontend built by Vite and served by Nginx/Caddy.
- AgentField control plane and agents as supervised services.
- HTTPS with Caddy, Nginx, or a managed load balancer.

### Container Platform

Possible after adding Dockerfiles:

- One container for backend.
- One static frontend container or static hosting service.
- Separate AgentField control plane.
- Separate agent worker containers.
- Managed secrets and logs.

### Managed Frontend + Backend

Possible split:

- Frontend on Vercel/Netlify after making API base configurable.
- Backend on Render/Railway/Fly.io or a VPS.
- AgentField and workers on a reachable private network.

## Health Checks

Backend:

```text
GET /health
```

AgentField:

```text
GET /health
```

Post-deployment verification should include seeded strong and malicious evaluations.

## Rollback Strategy

No release automation exists yet. A first production deployment should define:

- Versioned releases.
- Database migration rollback plan.
- Environment rollback plan.
- Known-good container/image tags.
- Manual verification checklist.
