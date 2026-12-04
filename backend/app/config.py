"""Application Configuration Module

Uses Pydantic BaseSettings to read environment configuration with strict validation.
Supports MariaDB 13.0.2 database architecture with connection pooling.
"""
from pathlib import Path
from typing import List, Optional
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

# Base directory of the repository
BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(BASE_DIR / "backend" / ".env"), str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    ENVIRONMENT: str = "development"
    PORT: int = 8000
    HOST: str = "127.0.0.1"
    DEBUG: bool = False
    APP_TIMEZONE: str = "UTC"

    # MariaDB 13.0.2 Database Settings
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3300
    DB_NAME: str = "shift_logbook"
    DB_USER: str = "shift_app"
    DB_PASSWORD: str = "ShiftApp@2026Secure!"
    DB_CHARSET: str = "utf8mb4"

    # Database Connection Pool Settings
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800

    # Security & Session Settings
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production-only-for-tests-32chars"
    SESSION_COOKIE_NAME: str = "shift_session_id"
    SESSION_COOKIE_PATH: str = "/"
    SESSION_MAX_AGE_SECONDS: int = 43200  # 12 hours
    SESSION_SECURE_COOKIE: bool = False   # Set True in production over HTTPS
    SESSION_SAME_SITE: str = "lax"

    # SQLite Legacy Reference Path (Used for data migration and reference)
    DATABASE_PATH: str = str(BASE_DIR / "backend" / "data" / "shift_logbook.db")

    # Rate Limiting
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # CORS Allowed Origins
    CORS_ALLOWED_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]

    @property
    def database_file_path(self) -> Path:
        path = Path(self.DATABASE_PATH)
        if not path.is_absolute():
            return BASE_DIR / path
        return path

    def get_database_url(self) -> URL:
        """Constructs an RFC-compliant SQLAlchemy URL handling special characters safely."""
        return URL.create(
            drivername="mysql+pymysql",
            username=self.DB_USER,
            password=self.DB_PASSWORD,
            host=self.DB_HOST,
            port=self.DB_PORT,
            database=self.DB_NAME,
            query={"charset": self.DB_CHARSET},
        )

    @model_validator(mode="after")
    def validate_database_config(self) -> "Settings":
        if not self.DB_HOST or not self.DB_HOST.strip():
            raise ValueError("DB_HOST environment variable cannot be empty.")
        if not self.DB_NAME or not self.DB_NAME.strip():
            raise ValueError("DB_NAME environment variable cannot be empty.")
        if not self.DB_USER or not self.DB_USER.strip():
            raise ValueError("DB_USER environment variable cannot be empty.")
        if not (1 <= self.DB_PORT <= 65535):
            raise ValueError(f"Invalid DB_PORT: {self.DB_PORT}. Must be between 1 and 65535.")
        return self


settings = Settings()
