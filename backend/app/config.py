from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "IPL Auction RAG API"
    app_env: str = Field(default="development", alias="APP_ENV")
    frontend_origin: str = Field(default="http://localhost:5173", alias="FRONTEND_ORIGIN")

    openrouter_api_key: str = Field(alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field(default="openai/gpt-4o-mini", alias="OPENROUTER_MODEL")

    dataset_path: Path = Field(default=Path("../dataset/IPLPlayerAuctionData.csv"), alias="DATASET_PATH")
    index_dir: Path = Field(default=Path("./data/index"), alias="INDEX_DIR")

    embedding_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL_NAME",
    )
    top_k: int = Field(default=5, alias="TOP_K")
    max_context_rows: int = Field(default=8, alias="MAX_CONTEXT_ROWS")


settings = Settings()
