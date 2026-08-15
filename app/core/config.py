from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ollama_base_url: str
    ollama_model: str
    ollama_embedding_model: str

    qdrant_url: str
    qdrant_collection: str


settings = Settings()