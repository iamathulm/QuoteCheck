"""Settings read from the environment, prefixed ``QUOTECHECK_``."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

Role = Literal["broker", "underwriter"]


class ApiToken(BaseModel):
    name: str
    role: Role
    token: SecretStr = Field(min_length=16)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="QUOTECHECK_",
        env_file=".env",
        # The .env file also holds keys for other libraries, such as GROQ_API_KEY.
        extra="ignore",
        # Otherwise a startup error would print the tokens.
        hide_input_in_errors=True,
    )

    model: str = "groq:openai/gpt-oss-120b"
    # Whether prompts, notes and replies are written into traces.
    trace_content: bool = False
    # Where the committed eval reports are.
    evals_results_dir: Path = Path(__file__).parents[3] / "evals" / "results"
    database_url: str = "sqlite+aiosqlite:///quotecheck.db"
    tokens: list[ApiToken] = []
    # One stage can take over a minute on a free tier that limits tokens per minute.
    stage_timeout_s: float = 180
