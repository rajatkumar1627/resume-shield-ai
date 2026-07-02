from datetime import UTC, datetime

from agentfield import Agent

from resumeshield.config import get_settings

settings = get_settings()

agent = Agent(
    node_id=settings.agentfield_node_id,
    agentfield_server=settings.agentfield_control_plane_url,
    dev_mode=True,
    callback_url=f"http://host.docker.internal:{settings.agentfield_agent_port}",
)


@agent.skill()
async def health_check() -> dict:
    return {
        "status": "healthy",
        "service": "ResumeShield AI",
        "agent": settings.agentfield_node_id,
        "agentfield_connected": True,
        "mock_mode": settings.mock_mode,
        "timestamp": datetime.now(UTC).isoformat(),
    }


if __name__ == "__main__":
    agent.serve(
        host="127.0.0.1",
        port=settings.agentfield_agent_port,
        dev=False,
    )
