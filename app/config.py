from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://healscrape:healscrape@localhost:5432/healscrape"
    database_url_sync: str = "postgresql://healscrape:healscrape@localhost:5432/healscrape"
    redis_url: str = "redis://localhost:6379"

    bright_data_api_key: str = ""
    bright_data_zone: str = ""
    bright_data_scraper_studio_id: str = ""
    bright_data_webhook_secret: str = ""

    llm_backend: str = "pollination"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.6-flash"

    app_env: str = "development"
    log_level: str = "INFO"
    snapshots_dir: str = "./snapshots"

    demo_target_url: str = "https://books.toscrape.com/catalogue/page-1.html"
    demo_site_name: str = "books-toscrape-demo"

    slack_webhook_url: str = ""
    discord_webhook_url: str = ""

    stealth_enabled: bool = True
    stealth_profile_count: int = 4

    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()
