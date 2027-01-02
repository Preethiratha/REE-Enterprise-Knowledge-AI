from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_NAME: str = "Enterprise Knowledge AI"
    APP_VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_STORAGE_BUCKET: str = "enterprise-documents"

    # PostgreSQL
    DATABASE_URL: str = ""
    ANALYTICS_READONLY_DATABASE_URL: str = ""

    # Qdrant
    QDRANT_URL: str = ""
    QDRANT_API_KEY: str = ""
    QDRANT_COLLECTION_NAME: str = "enterprise_knowledge_chunks"
    QDRANT_LOCAL_PATH: str = "./qdrant_data"

    # Neo4j
    NEO4J_URI: str = ""
    NEO4J_USERNAME: str = "neo4j"
    NEO4J_PASSWORD: str = ""

    # Hosted Inference Provider ("gemini" or "huggingface")
    INFERENCE_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"
    GEMINI_LLM_MODEL: str = "gemini-3.5-flash-lite"

    # Hugging Face Hosted Inference
    HUGGINGFACE_API_TOKEN: str = ""
    HF_EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    HF_EMBEDDING_DIM: int = 384
    HF_LLM_MODEL: str = "mistralai/Mistral-7B-Instruct-v0.3"

    # Limits & Retrieval
    MAX_UPLOAD_SIZE_MB: int = 20
    DEFAULT_CHUNK_SIZE: int = 512
    DEFAULT_CHUNK_OVERLAP: int = 64
    DEFAULT_TOP_K: int = 5

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        for local_origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
            if local_origin not in origins:
                origins.append(local_origin)
        return origins


@lru_cache
def get_settings() -> Settings:
    return Settings()
