from __future__ import annotations

from datetime import UTC, datetime
import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from resumeshield.config import Settings
from resumeshield.schemas import AgentFieldHealth, HealthResponse

AGENT_NAME = "system-health-agent"
SKILL_NAME = "health_check"
EXECUTION_TARGET = f"{AGENT_NAME}.{SKILL_NAME}"


def health_check(settings: Settings, timeout_seconds: float = 1.5) -> HealthResponse:
    agentfield = check_agentfield_health(settings, timeout_seconds=timeout_seconds)
    status = "healthy" if agentfield.connected and agentfield.agent_registered else "degraded"
    return HealthResponse(
        status=status,
        agentfield=agentfield,
        agentfield_connected=agentfield.connected and agentfield.agent_registered,
        mock_mode=settings.mock_mode,
        timestamp=datetime.now(UTC),
    )


def check_agentfield_health(
    settings: Settings,
    timeout_seconds: float = 1.5,
) -> AgentFieldHealth:
    control_plane_url = settings.agentfield_control_plane_url.rstrip("/")
    execution_endpoint = f"{control_plane_url}/api/v1/execute/{EXECUTION_TARGET}"

    try:
        health_payload = _get_json(f"{control_plane_url}/health", timeout_seconds)
        discovery_payload = _get_json(
            f"{control_plane_url}/api/v1/discovery/capabilities",
            timeout_seconds,
        )
    except (HTTPError, TimeoutError, URLError, OSError, ValueError) as exc:
        return AgentFieldHealth(
            connected=False,
            control_plane_url=control_plane_url,
            agent_registered=False,
            agent_id=settings.agentfield_node_id,
            execution_endpoint=execution_endpoint,
            error=str(exc),
        )

    agent_registered = _discovery_contains_agent(
        discovery_payload,
        settings.agentfield_node_id,
    )
    control_plane_healthy = _control_plane_is_healthy(health_payload)

    return AgentFieldHealth(
        connected=control_plane_healthy,
        control_plane_url=control_plane_url,
        agent_registered=agent_registered,
        agent_id=settings.agentfield_node_id,
        execution_endpoint=execution_endpoint,
    )


def invoke_agentfield_health_check(
    settings: Settings,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    control_plane_url = settings.agentfield_control_plane_url.rstrip("/")
    endpoint = f"{control_plane_url}/api/v1/execute/{EXECUTION_TARGET}"
    return _post_json(endpoint, {"input": {}}, timeout_seconds)


def _control_plane_is_healthy(payload: dict[str, Any]) -> bool:
    if payload.get("status") == "healthy":
        return True

    checks = payload.get("checks")
    if isinstance(checks, dict):
        return all(
            isinstance(check, dict) and check.get("status") == "healthy"
            for check in checks.values()
        )

    return False


def _discovery_contains_agent(payload: dict[str, Any], agent_id: str) -> bool:
    text = json.dumps(payload).lower()
    return agent_id.lower() in text


def _get_json(url: str, timeout_seconds: float) -> dict[str, Any]:
    request = Request(url, method="GET")
    with urlopen(request, timeout=timeout_seconds) as response:
        return json.loads(response.read().decode("utf-8"))


def _post_json(
    url: str,
    payload: dict[str, Any],
    timeout_seconds: float,
) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=timeout_seconds) as response:
        return json.loads(response.read().decode("utf-8"))
