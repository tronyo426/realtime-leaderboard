"""Tests for the analytics pipeline."""

import asyncio

import pytest

from analytics.data_models import PageViewEvent
from analytics.pipeline import AnalyticsPipeline
from config import AppConfig, ScraperConfig, TinybirdConfig, ModalConfig


@pytest.fixture
def app_config():
    return AppConfig(
        tinybird=TinybirdConfig(token="test-token", base_url="https://api.test.tinybird.co"),
        scraper=ScraperConfig(target_url="https://www.toyota.com/"),
        modal=ModalConfig(),
    )


@pytest.fixture
def event_queue():
    return asyncio.Queue()


class TestPipelineInit:
    def test_init(self, app_config, event_queue):
        pipeline = AnalyticsPipeline(app_config, event_queue, batch_size=10)
        assert pipeline.events_processed == 0
        assert pipeline._running is False

    def test_custom_batch_size(self, app_config, event_queue):
        pipeline = AnalyticsPipeline(app_config, event_queue, batch_size=200)
        assert pipeline.tinybird.batch_size == 200


class TestPipelineStop:
    @pytest.mark.asyncio
    async def test_stop_sets_flag(self, app_config, event_queue):
        pipeline = AnalyticsPipeline(app_config, event_queue)
        pipeline._running = True
        await pipeline.stop()
        assert pipeline._running is False
