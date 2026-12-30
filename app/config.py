from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings come from environment variables; these defaults suit your own computer."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://guardian@127.0.0.1:54329/guardian"
    # Turn on wherever the site uses https, so the login cookie is never sent unprotected.
    secure_cookies: bool = False
    # Seals the history. Keep the real one outside the database and out of Git.
    history_key: SecretStr = SecretStr("only-for-your-own-computer")
    pass_seconds: int = 60
    session_hours: int = 12
    invitation_days: int = 7


settings = Settings()
