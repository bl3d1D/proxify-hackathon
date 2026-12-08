"""Runtime settings.

Values come from the environment or a local ``.env`` file. The skill file path
defaults to the copied starter catalog at the repository root. ``jwt_secret``
signs login tokens. Override it outside this local app.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parent


def default_skills_path() -> Path:
    return REPO_ROOT / "skills.json"


def default_database_url() -> str:
    database_path = BACKEND_ROOT / "data" / "metamorphosis.db"
    return f"sqlite:///{database_path}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(default_factory=default_database_url)
    skills_path: Path = Field(default_factory=default_skills_path)
    cors_origins: str = "http://127.0.0.1:4317,http://localhost:4317"
    jwt_secret: str = "local-dev-only-metamorphosis-jwt"
    jwt_ttl_hours: int = 24 * 14
    llm_enabled: bool = True
    llm_api_key: str = ""
    llm_base_url: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 15.0

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_llm_base_url(self) -> str:
        if self.llm_base_url.strip():
            return self.llm_base_url.strip().rstrip("/")
        if self.llm_api_key.strip():
            return "https://api.openai.com/v1"
        return "http://127.0.0.1:11434/v1"

    @property
    def resolved_llm_model(self) -> str:
        if self.llm_model.strip():
            return self.llm_model.strip()
        if self.llm_api_key.strip():
            return "gpt-4o-mini"
        return "qwen2.5:7b"

    @property
    def llm_provider_mode(self) -> str:
        if not self.llm_enabled:
            return "disabled"
        if self.llm_api_key.strip():
            return "custom_api"
        return "local_open_source"


@lru_cache
def get_settings() -> Settings:
    return Settings()
