"""Settings from environment variables, or from .env in the main folder."""

from enum import StrEnum
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).parents[2] / ".env"


class SourceName(StrEnum):
    DEMO = "demo"
    EDAMAM = "edamam"


class Settings(BaseSettings):
    # Without hide_input_in_errors, a mistake in .env could print a key.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True
    )

    recipe_source: SourceName = SourceName.DEMO
    # SecretStr shows as "**********" if it is ever printed or logged.
    edamam_app_id: SecretStr = SecretStr("")
    edamam_app_key: SecretStr = SecretStr("")
