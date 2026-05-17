"""Application configuration — loaded from environment variables."""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # App
    app_name: str = "ChatbotForEveryone"
    app_env: str = "development"
    debug: bool = False
    version: str = "1.0.0"

    # Database
    database_url: str = "postgresql://cfe:cfe@localhost:5432/cfe"
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Auth
    jwt_secret: str = "change-me-in-production-use-256-bit-hex"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440  # 24 hours

    # OpenAI
    openai_api_key: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    openai_embedding_dim: int = 384

    # S3 (Backblaze B2 compatible)
    s3_endpoint: str = ""
    s3_bucket: str = "cfe-documents"
    s3_access_key: str = ""
    s3_secret_key: str = ""

    # Encryption (for BYO vector DB credentials)
    encryption_key: str = ""  # 32-byte Fernet key, base64-encoded

    # Stripe
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""

    # CORS
    allowed_origins: str = "http://localhost:3000,http://localhost:5173"

    # RAG
    chunk_size: int = 500
    chunk_overlap: int = 50
    min_chunk_length: int = 50
    rag_top_k: int = 4

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()