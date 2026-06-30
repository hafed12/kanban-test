from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+asyncpg://kanban:kanban@localhost:5432/kanban"
    secret_key: str = "super-secret-key-change-in-production"


settings = Settings()
