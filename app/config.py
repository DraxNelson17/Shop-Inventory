import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    log_level: str
    app_env: str
    version: str

    @classmethod
    def from_env(cls) -> "Settings":
        url = os.getenv("DATABASE_URL", "sqlite:///./shop.db")
        # Hosts often supply postgres:// URLs; tell SQLAlchemy to use psycopg 3.
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                url = "postgresql+psycopg://" + url[len(prefix):]
        return cls(
            database_url=url,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            app_env=os.getenv("APP_ENV", "development"),
            version=os.getenv("RENDER_GIT_COMMIT", "dev")[:7],
        )
