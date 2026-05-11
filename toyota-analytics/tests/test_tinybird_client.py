"""Tests for the Tinybird client."""

import asyncio
import json

import pytest

from analytics.data_models import NavigationEvent, PageViewEvent
from analytics.tinybird_client import DATASOURCE_MAP, TinybirdClient
from config import TinybirdConfig


@pytest.fixture
def tinybird_config():
    return TinybirdConfig(
        token="test-token",
        base_url="https://api.test.tinybird.co",
    )


@pytest.fixture
def client(tinybird_config):
    return TinybirdClient(tinybird_config, batch_size=3)


class TestDatasourceMapping:
    def test_all_event_types_mapped(self):
        expected_types = [
            "page_view",
            "navigation",
            "page_performance",
            "vehicle_listing",
            "user_journey_step",
            "content_change",
            "sitemap_update",
        ]
        for event_type in expected_types:
            assert event_type in DATASOURCE_MAP, f"Missing mapping for {event_type}"

    def test_datasource_names(self):
        assert DATASOURCE_MAP["page_view"] == "page_views"
        assert DATASOURCE_MAP["navigation"] == "navigation_events"
        assert DATASOURCE_MAP["page_performance"] == "page_performance"


class TestTinybirdClientConfig:
    def test_urls(self, tinybird_config):
        assert tinybird_config.events_url == "https://api.test.tinybird.co/v0/events"
        assert tinybird_config.query_url == "https://api.test.tinybird.co/v0/sql"
        assert tinybird_config.pipes_url == "https://api.test.tinybird.co/v0/pipes"
        assert tinybird_config.datasources_url == "https://api.test.tinybird.co/v0/datasources"


class TestEventBuffering:
    @pytest.mark.asyncio
    async def test_buffer_event(self, client):
        event = PageViewEvent(
            url="https://www.toyota.com/",
            status_code=200,
            response_time_ms=100.0,
        )
        # Buffer without flushing (batch_size=3)
        # We mock the send to avoid actual HTTP calls
        client._send_batch = lambda ds, events: asyncio.coroutine(lambda: {"quarantined_rows": 0})()
        await client.send_event(event)
        assert "page_views" in client._buffers
        assert len(client._buffers["page_views"]) == 1

    @pytest.mark.asyncio
    async def test_buffer_multiple_types(self, client):
        client._send_batch = lambda ds, events: asyncio.coroutine(lambda: {"quarantined_rows": 0})()

        pv = PageViewEvent(url="https://www.toyota.com/", status_code=200, response_time_ms=100.0)
        nav = NavigationEvent(source_url="https://www.toyota.com/", target_url="https://www.toyota.com/camry")

        await client.send_event(pv)
        await client.send_event(nav)

        assert "page_views" in client._buffers
        assert "navigation_events" in client._buffers


class TestTinybirdClientLifecycle:
    @pytest.mark.asyncio
    async def test_close_without_open(self, client):
        # Should not raise
        await client.close()
