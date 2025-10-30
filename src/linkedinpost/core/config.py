"""Configuration management for the LinkedIn Post Generation Framework."""

import os
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings


class DatabaseConfig(BaseModel):
    """Database configuration."""
    
    url: str = Field(default="sqlite:///data/app.db")
    echo: bool = Field(default=False)
    pool_size: int = Field(default=5)
    max_overflow: int = Field(default=10)


class QdrantConfig(BaseModel):
    """Qdrant vector database configuration."""
    
    host: str = Field(default="localhost")
    port: int = Field(default=6333)
    collection_name: str = Field(default="content_embeddings")
    vector_size: int = Field(default=384)  # sentence-transformers/all-MiniLM-L6-v2
    distance: str = Field(default="Cosine")


class RedisConfig(BaseModel):
    """Redis configuration for caching and task queues."""
    
    host: str = Field(default="localhost")
    port: int = Field(default=6379)
    db: int = Field(default=0)
    password: Optional[str] = Field(default=None)


class ScrapingConfig(BaseModel):
    """Scraping configuration."""
    
    instagram: Dict[str, Any] = Field(default={
        "rate_limit": 100,  # requests per hour
        "max_retries": 3,
        "timeout": 30,
        "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    
    youtube: Dict[str, Any] = Field(default={
        "api_key": None,
        "quota_limit": 10000,  # daily quota
        "max_retries": 3,
        "timeout": 30
    })


class ProcessingConfig(BaseModel):
    """Content processing configuration."""
    
    whisper: Dict[str, Any] = Field(default={
        "model": "large-v2",
        "language": "auto",
        "device": "auto",
        "compute_type": "auto"
    })
    
    llm: Dict[str, Any] = Field(default={
        "provider": "openai",
        "model": "gpt-4",
        "temperature": 0.7,
        "max_tokens": 2000
    })


class GenerationConfig(BaseModel):
    """Post generation configuration."""
    
    max_post_length: int = Field(default=3000)
    min_engagement_score: float = Field(default=0.7)
    variations_count: int = Field(default=3)
    include_hashtags: bool = Field(default=True)
    max_hashtags: int = Field(default=5)


class MonitoringConfig(BaseModel):
    """Monitoring and logging configuration."""
    
    log_level: str = Field(default="INFO")
    metrics_enabled: bool = Field(default=True)
    alerting: Dict[str, Any] = Field(default={
        "email": None,
        "webhook": None
    })


class Config(BaseSettings):
    """Main configuration class."""
    
    # Environment
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    
    # API Keys
    openai_api_key: Optional[str] = Field(default=None)
    youtube_api_key: Optional[str] = Field(default=None)
    
    # Database configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    qdrant: QdrantConfig = Field(default_factory=QdrantConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
    
    # Agent configurations
    scraping: ScrapingConfig = Field(default_factory=ScrapingConfig)
    processing: ProcessingConfig = Field(default_factory=ProcessingConfig)
    generation: GenerationConfig = Field(default_factory=GenerationConfig)
    monitoring: MonitoringConfig = Field(default_factory=MonitoringConfig)
    
    # File paths
    data_dir: Path = Field(default=Path("data"))
    logs_dir: Path = Field(default=Path("logs"))
    temp_dir: Path = Field(default=Path("temp"))
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        
    @validator("data_dir", "logs_dir", "temp_dir", pre=True)
    def create_directories(cls, v):
        """Create directories if they don't exist."""
        if isinstance(v, str):
            v = Path(v)
        v.mkdir(parents=True, exist_ok=True)
        return v
    
    @validator("openai_api_key", "youtube_api_key", pre=True)
    def load_from_env(cls, v, field):
        """Load API keys from environment variables."""
        if v is None:
            env_key = f"{field.name.upper()}"
            v = os.getenv(env_key)
        return v


# Global config instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get the global configuration instance."""
    global _config
    if _config is None:
        _config = Config()
    return _config


def set_config(config: Config) -> None:
    """Set the global configuration instance."""
    global _config
    _config = config
