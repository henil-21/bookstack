from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    APP_NAME: str = "BookStack API"
    CORS_ORIGINS: str = "http://localhost:5173"

    # Library policy settings
    MAX_ACTIVE_BORROWS: int = 3
    LOAN_DURATION_DAYS: int = 14
    FINE_PER_DAY: int = 5  # INR per overdue day

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()