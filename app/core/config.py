from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "dipl"
    PROJECT_CITY: str = "Иркутск"
    ENV: str = "dev"

    DATABASE_URL: str | None = None
    REDIS_URL: str | None = None

    SECRET_KEY: str | None = None
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    FRONTEND_URL: str = "http://localhost:5173"
    STRICT_SCHEMA_CHECK: bool = True

    VKID_CLIENT_ID: str | None = None
    VKID_CLIENT_SECRET: str | None = None
    VKID_REDIRECT_URI: str | None = None
    VKID_SCOPES: str = "email phone"
    VKID_AUTH_URL: str = "https://id.vk.ru/authorize"
    VKID_TOKEN_URL: str = "https://id.vk.com/oauth2/auth"
    VKID_USER_INFO_URL: str = "https://id.vk.com/oauth2/user_info"
    VKID_API_VERSION: str = "5.199"

    MODERATION_DELAY_SECONDS: int = 120
    MODERATION_POLL_SECONDS: int = 15
    MODERATION_BATCH_SIZE: int = 50
    MODERATION_BLOCKED_TERMS: str = "казино,ставки,наркотик,экстремизм,18+"
    UPLOADS_ROOT: str = "uploads"
    AVATAR_MAX_MB: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True
settings = Settings()
