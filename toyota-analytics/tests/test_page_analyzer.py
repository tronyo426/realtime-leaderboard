"""Tests for page analyzer utilities."""

from scraper.page_analyzer import compute_content_score


class TestContentScore:
    def test_fast_rich_page(self):
        score = compute_content_score(
            num_images=10,
            num_internal_links=20,
            has_structured_data=True,
            content_size=50000,
            response_time_ms=300,
        )
        # Should score high for fast, rich content
        assert score >= 60

    def test_slow_minimal_page(self):
        score = compute_content_score(
            num_images=0,
            num_internal_links=0,
            has_structured_data=False,
            content_size=500,
            response_time_ms=5000,
        )
        # Should score low
        assert score <= 40

    def test_score_capped_at_100(self):
        score = compute_content_score(
            num_images=100,
            num_internal_links=100,
            has_structured_data=True,
            content_size=100000,
            response_time_ms=100,
        )
        assert score <= 100.0

    def test_score_non_negative(self):
        score = compute_content_score(
            num_images=0,
            num_internal_links=0,
            has_structured_data=False,
            content_size=0,
            response_time_ms=100000,
        )
        assert score >= 0
