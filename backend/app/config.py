"""Application settings loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SITEMINT_", env_file=".env", extra="ignore")

    app_name: str = "MYRIAD SITEMINT"
    database_url: str = "sqlite:///./sitemint.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_per_minute: int = 60
    scan_rate_limit_per_minute: int = 10

    # Crawl defaults and hard caps.
    default_max_pages: int = 25
    max_pages_cap: int = 200
    default_max_depth: int = 2
    max_depth_cap: int = 5
    concurrency: int = 4
    crawl_delay_ms: int = 100
    request_timeout_s: float = 15.0
    max_response_bytes: int = 3_000_000
    max_html_bytes: int = 2_000_000
    max_redirects: int = 8
    max_external_link_checks: int = 30

    # Optional PageSpeed Insights for measured Core Web Vitals.
    pagespeed_api_key: str = ""

    # Optional OpenAI-compatible AI assistant (all optional).
    ai_api_base: str = "https://api.openai.com/v1"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_temperature: float = 0.2
    ai_max_tokens: int = 700
    ai_timeout_s: float = 45.0

    # Scoring weights (must sum to 1.0).
    weight_seo: float = 0.25
    weight_performance: float = 0.20
    weight_accessibility: float = 0.20
    weight_security: float = 0.20
    weight_technical: float = 0.15

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def default_weights(self) -> dict[str, float]:
        raw = {
            "seo": self.weight_seo,
            "performance": self.weight_performance,
            "accessibility": self.weight_accessibility,
            "security": self.weight_security,
            "technical": self.weight_technical,
        }
        total = sum(raw.values()) or 1.0
        return {k: round(v / total, 4) for k, v in raw.items()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
