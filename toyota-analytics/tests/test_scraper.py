"""Tests for the Toyota web scraper."""

import asyncio

import pytest

from config import ScraperConfig
from scraper.toyota_scraper import ToyotaScraper


@pytest.fixture
def scraper_config():
    return ScraperConfig(
        target_url="https://www.toyota.com/",
        scrape_interval=300,
        max_concurrent=5,
        max_depth=2,
        request_timeout=10,
        user_agent="TestBot/1.0",
    )


@pytest.fixture
def event_queue():
    return asyncio.Queue()


@pytest.fixture
def scraper(scraper_config, event_queue):
    return ToyotaScraper(scraper_config, event_queue)


class TestURLNormalization:
    def test_normalize_absolute(self, scraper):
        result = scraper._normalize_url(
            "https://www.toyota.com/camry", "https://www.toyota.com/"
        )
        assert result == "https://www.toyota.com/camry"

    def test_normalize_relative(self, scraper):
        result = scraper._normalize_url("/camry", "https://www.toyota.com/")
        assert result == "https://www.toyota.com/camry"

    def test_normalize_strips_fragment(self, scraper):
        result = scraper._normalize_url(
            "https://www.toyota.com/camry#specs", "https://www.toyota.com/"
        )
        assert result == "https://www.toyota.com/camry"

    def test_normalize_preserves_query(self, scraper):
        result = scraper._normalize_url(
            "/search?q=camry", "https://www.toyota.com/"
        )
        assert result == "https://www.toyota.com/search?q=camry"

    def test_normalize_rejects_javascript(self, scraper):
        assert scraper._normalize_url("javascript:void(0)", "https://www.toyota.com/") is None

    def test_normalize_rejects_mailto(self, scraper):
        assert scraper._normalize_url("mailto:test@test.com", "https://www.toyota.com/") is None

    def test_normalize_rejects_empty(self, scraper):
        assert scraper._normalize_url("", "https://www.toyota.com/") is None

    def test_normalize_rejects_anchor_only(self, scraper):
        assert scraper._normalize_url("#section", "https://www.toyota.com/") is None


class TestDomainChecks:
    def test_same_domain(self, scraper):
        assert scraper._is_same_domain("https://www.toyota.com/camry") is True

    def test_different_domain(self, scraper):
        assert scraper._is_same_domain("https://www.honda.com/") is False

    def test_empty_netloc(self, scraper):
        assert scraper._is_same_domain("/camry") is True


class TestLinkClassification:
    def test_anchor(self, scraper):
        assert scraper._classify_link("#section") == "anchor"

    def test_internal(self, scraper):
        assert scraper._classify_link("https://www.toyota.com/camry") == "internal"

    def test_external(self, scraper):
        assert scraper._classify_link("https://www.google.com") == "external"


class TestPageCategorization:
    def test_home(self, scraper):
        assert scraper._categorize_page("https://www.toyota.com/", "") == "home"

    def test_model_page(self, scraper):
        assert scraper._categorize_page("https://www.toyota.com/camry", "Camry") == "model"

    def test_build_page(self, scraper):
        assert scraper._categorize_page("https://www.toyota.com/configurator/build", "") == "build"

    def test_dealer_page(self, scraper):
        assert scraper._categorize_page("https://www.toyota.com/find-a-dealer", "") == "dealer"

    def test_finance_page(self, scraper):
        assert scraper._categorize_page("https://www.toyota.com/finance", "") == "finance"

    def test_other_page(self, scraper):
        assert scraper._categorize_page("https://www.toyota.com/about", "") == "other"


class TestContentChangeDetection:
    def test_no_previous(self, scraper):
        result = scraper._detect_content_changes("https://www.toyota.com/", "hash1")
        assert result is None

    def test_same_content(self, scraper):
        scraper._detect_content_changes("https://www.toyota.com/", "hash1")
        result = scraper._detect_content_changes("https://www.toyota.com/", "hash1")
        assert result is None

    def test_changed_content(self, scraper):
        scraper._detect_content_changes("https://www.toyota.com/", "hash1")
        result = scraper._detect_content_changes("https://www.toyota.com/", "hash2")
        assert result is not None
        assert result.change_type == "modified"
        assert result.url == "https://www.toyota.com/"
