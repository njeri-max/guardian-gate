from typing import Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_KEY = "only-for-your-own-computer"


class Settings(BaseSettings):
    """Settings come from environment variables; these defaults suit your own computer."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://guardian@127.0.0.1:54329/guardian"
    # Turn on wherever the site uses https, so the login cookie is never sent unprotected.
    secure_cookies: bool = False
    # Seals the history. Keep the real one outside the database and out of Git.
    history_key: SecretStr = SecretStr(LOCAL_KEY)
    # Lets anyone open a private pretend school. Never turn on where real families are stored.
    demo: bool = False
    pass_seconds: int = 60
    session_hours: int = 12
    invitation_days: int = 7

    @field_validator("database_url")
    @classmethod
    def name_the_driver(cls, url: str) -> str:
        """Hosts hand out postgres:// addresses; SQLAlchemy also wants to know the driver."""
        kind, _, rest = url.partition("://")
        return f"postgresql+psycopg://{rest}" if kind in {"postgres", "postgresql"} else url

    @model_validator(mode="after")
    def refuse_the_public_key(self) -> Self:
        if self.secure_cookies and self.history_key.get_secret_value() in {"", LOCAL_KEY}:
            raise ValueError("Set HISTORY_KEY to a private value before going online")
        return self


settings = Settings()
