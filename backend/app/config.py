"""Configuration management for the parking detection system."""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # API Settings
    API_TITLE: str = "Parking Detection API"
    API_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://parking_user:parking_pass@postgres:5432/parking"
    )
    
    # Redis
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://redis:6379")
    REDIS_TTL: int = 60
    
    # YOLO Model
    YOLO_MODEL_PATH: str = os.getenv("YOLO_MODEL_PATH", "yolov8n.pt")
    YOLO_CONF_THRESHOLD: float = 0.25
    YOLO_IOU_THRESHOLD: float = 0.45
    
    # Tracking
    TRACK_THRESH: float = 0.5
    MATCH_THRESH: float = 0.8
    MAX_TIME_LOST: int = 30
    
    # Occupancy Detection
    OCCUPANCY_ALPHA: float = 0.3
    OCCUPANCY_LOW_THRESH: float = 0.15
    OCCUPANCY_HIGH_THRESH: float = 0.25
    OCCUPANCY_COOLDOWN: int = 15
    
    # Video Processing
    TARGET_FPS: int = 30
    FRAME_QUEUE_SIZE: int = 3
    BROADCAST_HZ: float = 5.0
    
    # CORS
    CORS_ORIGINS: list = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

