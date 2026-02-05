from pydantic_settings import BaseSettings

class Settings(BaseSettings):
   
    BATCH_SIZE: int = 4
    UPLOAD_DIR: str = "uploads"
    
    class Config:
        env_file = ".env"

settings = Settings()