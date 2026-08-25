import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置，默认值适合本地演示，生产环境请通过环境变量覆盖。"""

    app_name: str = "meeting-summarizer"
    host: str = "0.0.0.0"
    port: int = 8000
    output_dir: Path = Path.cwd() / "outputs" if os.name == "nt" else Path("/root/meeting-summarizer/outputs")
    log_level: str = "INFO"
    asr_mode: str = "mock"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 60.0
    max_transcript_chars: int = 200_000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()

