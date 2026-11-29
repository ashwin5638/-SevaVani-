from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional
import json
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # App
    app_env: str = Field(default="development", alias="APP_ENV")
    port: int = Field(default=8000, alias="PORT")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://sevavani:sevavani@localhost:5432/sevavani",
        alias="DATABASE_URL",
    )

    # Redis
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    # JWT
    jwt_secret: str = Field(alias="JWT_SECRET")
    jwt_refresh_secret: str = Field(alias="JWT_REFRESH_SECRET")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # S3 / MinIO
    s3_endpoint: str = Field(default="http://localhost:9000", alias="S3_ENDPOINT")
    s3_bucket: str = Field(default="sevavani-audio", alias="S3_BUCKET")
    s3_region: str = Field(default="ap-south-1", alias="S3_REGION")
    s3_access_key: str = Field(default="minioadmin", alias="S3_ACCESS_KEY")
    s3_secret_key: str = Field(default="minioadmin", alias="S3_SECRET_KEY")

    # Local storage fallback (for dev without MinIO)
    local_storage_path: str = Field(default="./local-storage", alias="LOCAL_STORAGE_PATH")
    use_local_storage: bool = Field(default=False, alias="USE_LOCAL_STORAGE")

    # AI Providers
    groq_api_key: Optional[str] = Field(default=None, alias="GROQ_API_KEY")
    groq_stt_model: str = Field(default="whisper-large-v3", alias="GROQ_STT_MODEL")
    groq_llm_model: str = Field(default="openai/gpt-oss-120b", alias="GROQ_LLM_MODEL")
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    stt_provider: str = Field(default="groq", alias="STT_PROVIDER")
    llm_model: str = Field(default="claude-sonnet-4-6", alias="LLM_MODEL")

    # Messaging
    sms_api_key: Optional[str] = Field(default=None, alias="SMS_API_KEY")
    firebase_service_account: Optional[str] = Field(default=None, alias="FIREBASE_SERVICE_ACCOUNT")

    @property
    def firebase_credentials(self) -> Optional[dict]:
        if self.firebase_service_account:
            return json.loads(self.firebase_service_account)
        return None

    @property
    def effective_storage_backend(self) -> str:
        """Return 's3' or 'local' based on config."""
        if self.use_local_storage or self.app_env == "development":
            return "local"
        return "s3"


settings = Settings()

# Ensure local storage directory exists
os.makedirs(settings.local_storage_path, exist_ok=True)