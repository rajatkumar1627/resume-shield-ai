from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = Field(default="development", alias="APP_ENV")
    mock_mode: bool = Field(default=False, alias="MOCK_MODE")
    model_provider: str = Field(default="transformers", alias="MODEL_PROVIDER")
    model_name: str = Field(default="google/flan-t5-base", alias="MODEL_NAME")
    model_api_key: str = Field(default="", alias="MODEL_API_KEY")
    huggingface_api_token: str = Field(default="", alias="HUGGINGFACE_API_TOKEN")
    agentfield_control_plane_url: str = Field(
        default="http://127.0.0.1:8080", alias="AGENTFIELD_CONTROL_PLANE_URL"
    )
    agentfield_node_id: str = Field(
        default="system-health-agent", alias="AGENTFIELD_NODE_ID"
    )
    agentfield_agent_port: int = Field(default=8001, alias="AGENTFIELD_AGENT_PORT")
    agentfield_security_agent_port: int = Field(
        default=8002, alias="AGENTFIELD_SECURITY_AGENT_PORT"
    )
    agentfield_scoring_agent_port: int = Field(
        default=8003, alias="AGENTFIELD_SCORING_AGENT_PORT"
    )
    agentfield_requirement_agent_port: int = Field(
        default=8008, alias="AGENTFIELD_REQUIREMENT_AGENT_PORT"
    )
    agentfield_candidate_agent_port: int = Field(
        default=8005, alias="AGENTFIELD_CANDIDATE_AGENT_PORT"
    )
    agentfield_interview_agent_port: int = Field(
        default=8006, alias="AGENTFIELD_INTERVIEW_AGENT_PORT"
    )
    agentfield_orchestrator_agent_port: int = Field(
        default=8007, alias="AGENTFIELD_ORCHESTRATOR_AGENT_PORT"
    )
    agentfield_call_timeout_seconds: float = Field(
        default=12, alias="AGENTFIELD_CALL_TIMEOUT_SECONDS"
    )
    agentfield_enable_gateway_evaluation: bool = Field(
        default=False, alias="AGENTFIELD_ENABLE_GATEWAY_EVALUATION"
    )
    backend_host: str = Field(default="127.0.0.1", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    frontend_origin: str = Field(
        default="http://127.0.0.1:5173", alias="FRONTEND_ORIGIN"
    )

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
