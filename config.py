from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    nvidia_api_key: str = ""
    nemotron_model: str = "nvidia/nemotron-3-nano-30b-a3b"
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"

    max_iterations: int = 3
    sandbox_timeout_seconds: int = 10


settings = Settings()
