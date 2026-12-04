"""Runtime settings.

Values come from the environment or a local ``.env`` file. Nothing here is a
secret in this slice. The skill file path defaults to the copied starter
catalog at the repository root.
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
    cors_origins: str = "http://127.0.0.1:4217,http://localhost:4217"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
