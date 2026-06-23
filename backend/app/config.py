from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "Engineering Intelligence Hub"
    QDRANT_HOST: str = "localhost"
    QDRANT_PORT: int = 6333
    QDRANT_MODE: str = "memory"  # "memory" = in-process, "server" = remote Qdrant
    QDRANT_COLLECTION: str = "engineering_docs"
    GOOGLE_API_KEY: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    LLM_MODEL: str = "gemini-1.5-flash"
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64
    TOP_K: int = 4

    class Config:
        env_file = ".env"


settings = Settings()
