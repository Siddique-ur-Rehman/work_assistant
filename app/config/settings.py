
import os
from dotenv import load_dotenv


load_dotenv()


def get_value(name):
    """Get one value from .env. Stop with a clear message if it's missing."""
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Missing {name} in your .env file")
    return value


class Settings:
    def __init__(self):
        
        self.app_db_url = get_value("APP_DB_URL")
                
        self.qdrant_url = get_value("QDRANT_URL")
        self.qdrant_api_key = get_value("QDRANT_API_KEY")
        self.llm_api_key = get_value("OMNIROUTE_API_KEY")
        self.base_url=get_value("OMNIROUTE_BASE_URL")
        self.max_retrieval_retries = int(os.getenv("MAX_RETRIEVAL_RETRIES", "2"))
        
        self.primary_model = get_value("OMNIROUTE_MODEL")
        self.fallback_model = get_value("FALLBACK_MODEL")
        self.embedding_model = get_value("EMBEDDING_MODEL")
        self.embedding_dimension = int(get_value("EMBEDDING_DIMENSION"))
        self.env = os.getenv("ENV", "dev")
        self.jwt_secret = get_value("JWT_SECRET")
        if len(self.jwt_secret) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        self.access_token_minutes = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
       



settings = Settings()