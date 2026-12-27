from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "MarketPilot"
    app_version: str = "2.0.0"
    marketpilot_environment: str = "development"
    marketpilot_data_mode: Literal["demo", "live"] = "demo"
    marketpilot_cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Live news refresh settings
    news_refresh_interval_seconds: int = 300
    news_auto_refresh_enabled: bool = True

    # LLM configuration
    llm_provider: Literal["gemini", "openai_compatible", "none"] = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    openai_compatible_base_url: str = ""
    openai_compatible_api_key: str = ""
    openai_compatible_model: str = ""

    # Supabase configuration (optional - SQLite fallback when unset)
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # Local fallback DB & auth
    sqlite_db_path: str = str(BASE_DIR / "marketpilot_local.db")
    local_auth_secret: str = "marketpilot-dev-secret-change-in-prod"
    session_ttl_hours: int = 12
    remember_session_days: int = 14
    login_rate_limit_max_attempts: int = 5
    login_rate_limit_window_seconds: int = 300

    # Bootstrap Admin (only created if no admin exists yet)
    bootstrap_admin_email: str = "admin@marketpilot.in"
    bootstrap_admin_password: str = "AdminPilot@2026!"

    # Optional SMTP for verification & password reset
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "noreply@marketpilot.in"
    app_public_url: str = "http://localhost:5173"

    # Optional external data provider keys
    news_api_key: str = ""
    alpha_vantage_api_key: str = ""

    # Default Watchtower thresholds
    default_volume_z_threshold: float = 2.5
    default_price_z_threshold: float = 2.5
    default_volatility_ratio_threshold: float = 1.8

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.marketpilot_cors_origins.split(",") if o.strip()]

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_anon_key.strip())

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def openai_compatible_configured(self) -> bool:
        return bool(
            self.openai_compatible_base_url.strip() and self.openai_compatible_api_key.strip()
        )

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host.strip() and self.smtp_from_email.strip())

    @property
    def is_development(self) -> bool:
        return self.marketpilot_environment.lower() in ("development", "dev", "test")


@lru_cache
def get_settings() -> Settings:
    return Settings()


_runtime_overrides: dict[str, Any] = {}


def get_active_data_mode() -> Literal["demo", "live"]:
    override = _runtime_overrides.get("data_mode")
    if override in ("demo", "live"):
        return override
    return get_settings().marketpilot_data_mode


def set_active_data_mode(mode: Literal["demo", "live"]) -> None:
    _runtime_overrides["data_mode"] = mode


def get_news_refresh_config() -> dict[str, Any]:
    s = get_settings()
    return {
        "refresh_interval_seconds": int(
            _runtime_overrides.get("news_refresh_interval_seconds", s.news_refresh_interval_seconds)
        ),
        "auto_refresh_enabled": bool(
            _runtime_overrides.get("news_auto_refresh_enabled", s.news_auto_refresh_enabled)
        ),
    }


def set_news_refresh_config(interval_seconds: int, auto_refresh: bool) -> dict[str, Any]:
    _runtime_overrides["news_refresh_interval_seconds"] = max(30, min(3600, int(interval_seconds)))
    _runtime_overrides["news_auto_refresh_enabled"] = bool(auto_refresh)
    return get_news_refresh_config()
