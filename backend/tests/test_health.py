from urllib.error import URLError

import pytest
from fastapi.testclient import TestClient

from resumeshield.agents import health_agent
from resumeshield.agents.health_agent import AGENT_NAME, SKILL_NAME, health_check
from resumeshield.config import Settings
from resumeshield.main import app


def test_default_settings_use_hugging_face_without_mock_mode() -> None:
    settings = Settings()

    assert settings.mock_mode is False
    assert settings.model_provider == "huggingface"
    assert settings.model_name == "google/flan-t5-base"
    assert settings.backend_port == 8000
    assert settings.agentfield_node_id == "system-health-agent"
    assert settings.agentfield_agent_port == 8001


def test_health_check_degraded_when_agentfield_unreachable(monkeypatch) -> None:
    settings = Settings(MOCK_MODE=False)

    def unreachable_get_json(url: str, timeout_seconds: float) -> dict:
        raise URLError("connection refused")

    monkeypatch.setattr(health_agent, "_get_json", unreachable_get_json)

    response = health_check(settings)

    assert response.status == "degraded"
    assert response.service == "ResumeShield AI"
    assert response.backend == "healthy"
    assert response.agentfield.connected is False
    assert response.agentfield_connected is False
    assert response.mock_mode is False


def test_mock_mode_does_not_force_agentfield_connected(monkeypatch) -> None:
    settings = Settings(MOCK_MODE=True)

    def fake_get_json(url: str, timeout_seconds: float) -> dict:
        if url.endswith("/health"):
            return {"status": "healthy"}
        return {"total_agents": 0, "agents": []}

    monkeypatch.setattr(health_agent, "_get_json", fake_get_json)

    response = health_check(settings)

    assert response.status == "degraded"
    assert response.agentfield.connected is True
    assert response.agentfield.agent_registered is False
    assert response.agentfield_connected is False


def test_health_check_healthy_when_control_plane_and_agent_present(monkeypatch) -> None:
    settings = Settings(MOCK_MODE=True)

    def fake_get_json(url: str, timeout_seconds: float) -> dict:
        if url.endswith("/health"):
            return {"checks": {"storage": {"status": "healthy"}}}
        return {"agents": [{"id": "system-health-agent"}]}

    monkeypatch.setattr(health_agent, "_get_json", fake_get_json)

    response = health_check(settings)

    assert response.status == "healthy"
    assert response.agentfield.connected is True
    assert response.agentfield.agent_registered is True
    assert response.agentfield_connected is True


def test_control_plane_connectivity_timeout(monkeypatch) -> None:
    settings = Settings()

    def timeout_get_json(url: str, timeout_seconds: float) -> dict:
        raise TimeoutError("timed out")

    monkeypatch.setattr(health_agent, "_get_json", timeout_get_json)

    response = health_check(settings)

    assert response.status == "degraded"
    assert response.agentfield.error == "timed out"


def test_agentfield_proxy_success(monkeypatch) -> None:
    settings = Settings()

    def fake_post_json(url: str, payload: dict, timeout_seconds: float) -> dict:
        return {"result": {"status": "healthy"}, "execution_id": "real-id"}

    monkeypatch.setattr(health_agent, "_post_json", fake_post_json)

    response = health_agent.invoke_agentfield_health_check(settings)

    assert response["result"]["status"] == "healthy"
    assert response["execution_id"] == "real-id"


def test_agentfield_proxy_failure(monkeypatch) -> None:
    settings = Settings()

    def failing_post_json(url: str, payload: dict, timeout_seconds: float) -> dict:
        raise URLError("unavailable")

    monkeypatch.setattr(health_agent, "_post_json", failing_post_json)

    with pytest.raises(URLError):
        health_agent.invoke_agentfield_health_check(settings)


def test_fastapi_health_uses_agentfield_status(monkeypatch) -> None:
    def fake_get_json(url: str, timeout_seconds: float) -> dict:
        if url.endswith("/health"):
            return {"status": "healthy"}
        return {"agents": []}

    monkeypatch.setattr(health_agent, "_get_json", fake_get_json)

    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["agentfield"]["connected"] is True
    assert payload["agentfield"]["agent_registered"] is False


def test_agent_and_skill_names_are_stable() -> None:
    assert AGENT_NAME == "system-health-agent"
    assert SKILL_NAME == "health_check"
