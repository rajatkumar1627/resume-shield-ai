from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from resumeshield.demo_data import DEMO_SCENARIOS, LARAVEL_JOB_DESCRIPTION
from resumeshield.evaluation_workflow import evaluate_candidate_workflow
from resumeshield.agents.health_agent import (
    AGENT_NAME,
    SKILL_NAME,
    health_check,
    invoke_agentfield_health_check,
)
from resumeshield.config import get_settings
from resumeshield.schemas import EvaluationRequest, EvaluationResult, HealthResponse

import asyncio
import json
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

app = FastAPI(title="ResumeShield AI", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

_EVALUATIONS: dict[str, EvaluationResult] = {}


@app.get("/health", response_model=HealthResponse)
def read_health() -> HealthResponse:
    return health_check(get_settings())


@app.get("/api/demo-scenarios")
def list_demo_scenarios() -> list[dict]:
    return [
        {
            "id": name,
            "candidate_name": scenario["candidate"].candidate_name,
            "job_description": LARAVEL_JOB_DESCRIPTION,
            "resume_text": scenario["resume_text"],
        }
        for name, scenario in DEMO_SCENARIOS.items()
    ]


@app.post("/api/evaluations", response_model=EvaluationResult)
async def create_evaluation(request: EvaluationRequest) -> EvaluationResult:
    settings = get_settings()
    agent_call = (
        _agentfield_call_if_ready(settings.agentfield_control_plane_url)
        if settings.agentfield_enable_gateway_evaluation
        else None
    )
    result = await evaluate_candidate_workflow(
        request,
        settings=settings,
        agent_call=agent_call,
    )
    _EVALUATIONS[result.evaluation_id] = result
    return result


@app.get("/api/evaluations/{evaluation_id}", response_model=EvaluationResult)
def get_evaluation(evaluation_id: str) -> EvaluationResult:
    result = _EVALUATIONS.get(evaluation_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return result


@app.post(f"/agents/{AGENT_NAME}/skills/{SKILL_NAME}")
def run_health_skill() -> dict:
    return {
        "proxy": "resumeshield-fastapi",
        "agentfield_response": invoke_agentfield_health_check(get_settings()),
    }


def _agentfield_call_if_ready(control_plane_url: str):
    required_agents = {
        "resume-security-agent",
        "requirement-analyst-agent",
        "candidate-evidence-agent",
        "resume-scoring-agent",
        "interview-planner-agent",
    }
    try:
        discovery = _get_json(
            f"{control_plane_url.rstrip('/')}/api/v1/discovery/capabilities",
            timeout_seconds=1.5,
        )
    except Exception:
        return None

    discovered = {}
    for item in discovery.get("capabilities", discovery.get("agents", [])):
        if not isinstance(item, dict):
            continue
        agent_id = item.get("agent_id") or item.get("id")
        if isinstance(agent_id, str):
            discovered[agent_id] = item.get("health_status", "unknown")
    if not required_agents.issubset(discovered):
        return None
    if any(discovered[agent] in {"inactive", "offline"} for agent in required_agents):
        return None

    async def call(target: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await asyncio.to_thread(
            _post_json,
            f"{control_plane_url.rstrip('/')}/api/v1/execute/{target}",
            {"input": payload},
            12,
        )

    return call


def _get_json(url: str, timeout_seconds: float) -> dict:
    with urlopen(url, timeout=timeout_seconds) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_json(url: str, payload: dict, timeout_seconds: float) -> dict:
    data = json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except URLError as exc:
        raise TimeoutError(str(exc)) from exc
