"""Application config — env'dan o'qiladi (pydantic-settings)."""
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Singleton sozlamalar."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ─── App ────────────────────────────────────────────────
    app_env: str = "dev"
    app_debug: bool = True
    app_secret_key: SecretStr = Field(..., alias="APP_SECRET_KEY")
    app_jwt_algorithm: str = "HS256"
    app_access_token_expire_min: int = 60
    app_refresh_token_expire_days: int = 14
    app_cors_origins: str = "http://localhost:5173"

    # ─── Postgres ───────────────────────────────────────────
    postgres_user: str = "aicall"
    postgres_password: SecretStr = Field(..., alias="POSTGRES_PASSWORD")
    postgres_db: str = "aicall"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    # ─── Redis ──────────────────────────────────────────────
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: str = ""

    # ─── MinIO ──────────────────────────────────────────────
    minio_root_user: str = "admin"
    minio_root_password: SecretStr = Field("admin12345", alias="MINIO_ROOT_PASSWORD")
    minio_host: str = "minio"
    minio_port: int = 9000
    minio_bucket: str = "aicall"
    minio_secure: bool = False

    # ─── Default super admin (seed) ─────────────────────────
    super_admin_email: str = Field("admin@aicall.local", alias="SUPER_ADMIN_EMAIL")
    super_admin_password: SecretStr = Field("changeme12345", alias="SUPER_ADMIN_PASSWORD")
    super_admin_full_name: str = "Super Admin"

    # ─── Encryption (Fernet) for SIP secrets ────────────────
    fernet_key: SecretStr = Field(..., alias="FERNET_KEY")

    # ─── Frontend URL (email links) ─────────────────────────
    frontend_url: str = "http://localhost:5173"

    # ─── SMTP ───────────────────────────────────────────────
    smtp_host: str = "mailhog"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: SecretStr = Field("", alias="SMTP_PASSWORD")
    smtp_from: str = "AI Call <noreply@aicall.local>"
    smtp_use_tls: bool = False
    smtp_use_starttls: bool = False

    # ─── AI providers (defaultlar) ──────────────────────────
    yandex_api_key: SecretStr = Field("", alias="YANDEX_API_KEY")
    yandex_tts_voice: str = "yulduz"
    yandex_tts_role: str = "friendly"
    yandex_tts_speed: float = 1.3

    gemini_api_key: SecretStr = Field("", alias="GEMINI_API_KEY")
    gemini_llm_model: str = "gemini-flash-lite-latest"

    koyiljon_url: str = ""
    koyiljon_api_key: SecretStr = Field("", alias="KOYILJON_API_KEY")

    # ─── SIP defaults ───────────────────────────────────────
    sip_host: str = ""
    sip_port: int = 5060
    sip_username: str = ""
    sip_password: SecretStr = Field("", alias="SIP_PASSWORD")

    # ─── Computed ───────────────────────────────────────────
    @property
    def database_url(self) -> str:
        pw = self.postgres_password.get_secret_value()
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{pw}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def database_url_sync(self) -> str:
        """Alembic uchun (sync driver)."""
        pw = self.postgres_password.get_secret_value()
        return (
            f"postgresql+psycopg://{self.postgres_user}:{pw}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def redis_url(self) -> str:
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/0"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.app_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
