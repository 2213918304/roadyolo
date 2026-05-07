from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    SECRET_KEY: str = "roadyolo-secret-key-change-in-production-2024"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    MODEL_PATH: str = "../runs/detect/roadyolo/weights/best.pt"
    DATABASE_URL: str = "mysql+aiomysql://root:password@localhost:3306/roadyolo?charset=utf8mb4"
    AMAP_WEB_SERVICE_KEY: str = ""
    DEMO_MODE: bool = False  # True=演示模式(自动写入mock数据), False=正式模式

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
