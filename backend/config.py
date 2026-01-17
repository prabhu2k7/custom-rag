from pydantic_settings import BaseSettings

class Config(BaseSettings):
    MAX_FILE_MB: float = 25.0
    MAX_TOTAL_MB: float = 200.0
    MAX_PAGES: int = 300
    MAX_CHARS: int = 3000000
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    EMBEDDING_MODEL: str = "text-embedding-ada-002"
    CHAT_MODEL: str = "gpt-3.5-turbo"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
