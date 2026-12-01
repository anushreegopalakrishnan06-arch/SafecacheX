from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    PROJECT_NAME: str = "SafeCache X"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True
    
    # Security & Auth
    REQUIRE_ADMIN_AUTH: bool = True
    SECRET_KEY: str = "safecache-x-dev-secret-key-change-in-production-12345"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    ALGORITHM: str = "HS256"
    
    # Database
    # Default to local SQLite for instant zero-config setup, supports PostgreSQL seamlessly
    DATABASE_URL: str = "sqlite:///./safecache.db"
    
    # Vector DB
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    
    # Embedding Model
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # Semantic Similarity Thresholds (Configurable)
    SIMILARITY_STRONG_THRESHOLD: float = 0.95
    SIMILARITY_POTENTIAL_THRESHOLD: float = 0.85
    SIMILARITY_WEAK_THRESHOLD: float = 0.70
    
    # Trust Score Thresholds
    TRUST_SERVE_THRESHOLD: float = 0.88
    TRUST_REVALIDATE_THRESHOLD: float = 0.72
    
    # LLM Providers (Configurable via environment)
    GEMINI_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    GROQ_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173"]


settings = Settings()
