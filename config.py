from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    nvidia_api_key: str = ""
    nemotron_model: str = "nvidia/nemotron-3.5-lightning-30b-a3b"
    # Nemotron 3.5 "thinks" before answering by default. The reasoning tokens count
    # against max_tokens, so with tight limits the visible answer can come back empty.
    # Off unless you explicitly want it.
    nemotron_reasoning: bool = False
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"

    max_iterations: int = 3
    sandbox_timeout_seconds: int = 10


settings = Settings()
