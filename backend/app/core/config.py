import os

from dotenv import load_dotenv

# Finds the .env file and loads its values into the environment.
load_dotenv()


class Settings:
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./musclemate.db")
    AUTO_CREATE_SCHEMA: bool = os.getenv("AUTO_CREATE_SCHEMA", "true").strip().lower() in {
        "1", "true", "yes", "on"
    }


settings = Settings()

# Stop immediately if the secret is missing, rather than failing in a confusing way later.
if not settings.SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing. Add it to backend/.env")
if len(settings.SECRET_KEY.encode("utf-8")) < 32:
    raise RuntimeError("SECRET_KEY must contain at least 32 characters. Generate a new random key.")
