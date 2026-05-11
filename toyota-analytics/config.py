"""
Configuration management for Toyota Website Analytics.

All sensitive values are loaded from environment variables.
Never hardcode API keys or tokens in source code.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class TinybirdConfig:
    """Tinybird real-time analytics configuration."""

    token: str = field(default_factory=lambda: os.environ.get("TINYBIRD_TOKEN", ""))
    base_url: str = field(
        default_factory=lambda: os.environ.get(
            "TINYBIRD_URL", "https://api.europe-west2.gcp.tinybird.co"
        )
    )

    @property
    def events_url(self) -> str:
        return f"{self.base_url}/v0/events"

    @property
    def query_url(self) -> str:
        return f"{self.base_url}/v0/sql"

    @property
    def pipes_url(self) -> str:
        return f"{self.base_url}/v0/pipes"

    @property
    def datasources_url(self) -> str:
        return f"{self.base_url}/v0/datasources"


@dataclass(frozen=True)
class ScraperConfig:
    """Web scraper configuration."""

    target_url: str = field(
        default_factory=lambda: os.environ.get(
            "TARGET_URL", "https://www.toyota.com/"
        )
    )
    scrape_interval: int = field(
        default_factory=lambda: int(
            os.environ.get("SCRAPE_INTERVAL_SECONDS", "300")
        )
    )
    max_concurrent: int = field(
        default_factory=lambda: int(
            os.environ.get("MAX_CONCURRENT_REQUESTS", "10")
        )
    )
    max_depth: int = field(
        default_factory=lambda: int(os.environ.get("MAX_DEPTH", "3"))
    )
    request_timeout: int = field(
        default_factory=lambda: int(os.environ.get("REQUEST_TIMEOUT", "30"))
    )
    user_agent: str = field(
        default_factory=lambda: os.environ.get(
            "USER_AGENT", "ToyotaAnalyticsBot/1.0"
        )
    )


@dataclass(frozen=True)
class ModalConfig:
    """Modal platform configuration."""

    token_id: str = field(
        default_factory=lambda: os.environ.get("MODAL_TOKEN_ID", "")
    )
    token_secret: str = field(
        default_factory=lambda: os.environ.get("MODAL_TOKEN_SECRET", "")
    )


@dataclass(frozen=True)
class AppConfig:
    """Root application configuration."""

    tinybird: TinybirdConfig = field(default_factory=TinybirdConfig)
    scraper: ScraperConfig = field(default_factory=ScraperConfig)
    modal: ModalConfig = field(default_factory=ModalConfig)


def get_config() -> AppConfig:
    """Return the application configuration singleton."""
    return AppConfig()
