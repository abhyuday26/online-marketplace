import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # App Settings
    PROJECT_NAME: str = "Online Marketplace"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"
    
    # Security
    # In production, change this to a secure random key
    SECRET_KEY: str = "SUPER_SECRET_MARKETPLACE_KEY_12345!@#$%"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Database
    # Default to sqlite+aiosqlite for local ease of setup
    DATABASE_URL: str = "sqlite+aiosqlite:///./marketplace.db"
    
    # Mocking Payment Details
    MOCK_PAYMENT_SUCCESS: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True
    )

settings = Settings()
