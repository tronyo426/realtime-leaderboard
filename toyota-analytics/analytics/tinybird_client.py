"""
Tinybird client for real-time analytics event ingestion and querying.

Handles batched event ingestion via the Tinybird Events API and
provides query helpers for the Pipes/SQL API.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import httpx
from pydantic import BaseModel
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from config import TinybirdConfig

logger = logging.getLogger(__name__)

# Mapping from event_type to Tinybird datasource name
DATASOURCE_MAP: dict[str, str] = {
    "page_view": "page_views",
    "navigation": "navigation_events",
    "page_performance": "page_performance",
    "vehicle_listing": "vehicle_listings",
    "user_journey_step": "user_journeys",
    "content_change": "content_changes",
    "sitemap_update": "sitemap_updates",
}


class TinybirdClient:
    """
    Async client for Tinybird event ingestion and queries.

    Supports both individual and batched event sending,
    with automatic retries on transient failures.
    """

    def __init__(self, config: TinybirdConfig, batch_size: int = 100):
        self.config = config
        self.batch_size = batch_size
        self._buffers: dict[str, list[dict]] = {}
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers={
                    "Authorization": f"Bearer {self.config.token}",
                    "Content-Type": "application/x-ndjson",
                },
                timeout=30.0,
            )
        return self._client

    async def close(self) -> None:
        """Flush remaining buffers and close the HTTP client."""
        await self.flush_all()
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    @retry(
        retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
    )
    async def _send_batch(
        self, datasource: str, events: list[dict]
    ) -> dict:
        """Send a batch of events to a Tinybird datasource."""
        client = await self._get_client()
        ndjson = "\n".join(json.dumps(e) for e in events)
        url = f"{self.config.events_url}?name={datasource}"

        resp = await client.post(url, content=ndjson)
        resp.raise_for_status()
        result = resp.json()

        logger.info(
            "Sent %d events to %s (quarantined=%d)",
            len(events),
            datasource,
            result.get("quarantined_rows", 0),
        )
        return result

    async def send_event(self, event: BaseModel) -> None:
        """
        Buffer a single event for batch sending.

        Events are grouped by datasource and flushed when the
        buffer reaches batch_size.
        """
        data = event.model_dump()
        event_type = data.get("event_type", "")
        datasource = DATASOURCE_MAP.get(event_type)

        if not datasource:
            logger.warning("Unknown event type: %s", event_type)
            return

        if datasource not in self._buffers:
            self._buffers[datasource] = []

        self._buffers[datasource].append(data)

        if len(self._buffers[datasource]) >= self.batch_size:
            await self.flush(datasource)

    async def flush(self, datasource: str) -> None:
        """Flush the buffer for a specific datasource."""
        events = self._buffers.pop(datasource, [])
        if not events:
            return
        try:
            await self._send_batch(datasource, events)
        except Exception:
            logger.exception(
                "Failed to send %d events to %s", len(events), datasource
            )
            # Re-buffer failed events for next attempt
            self._buffers.setdefault(datasource, []).extend(events)

    async def flush_all(self) -> None:
        """Flush all buffered events across all datasources."""
        datasources = list(self._buffers.keys())
        for ds in datasources:
            await self.flush(ds)

    async def query(self, sql: str) -> dict[str, Any]:
        """
        Execute a SQL query against Tinybird and return results.

        Uses the Tinybird SQL query API for ad-hoc analytics.
        """
        client = await self._get_client()
        resp = await client.get(
            self.config.query_url,
            params={"q": sql},
            headers={
                "Authorization": f"Bearer {self.config.token}",
                "Content-Type": "application/json",
            },
        )
        resp.raise_for_status()
        return resp.json()

    async def get_pipe(self, pipe_name: str, params: dict | None = None) -> dict:
        """Query a Tinybird pipe endpoint."""
        client = await self._get_client()
        url = f"{self.config.pipes_url}/{pipe_name}.json"
        resp = await client.get(
            url,
            params=params or {},
            headers={
                "Authorization": f"Bearer {self.config.token}",
                "Content-Type": "application/json",
            },
        )
        resp.raise_for_status()
        return resp.json()

    async def create_datasource(self, name: str, schema: str) -> dict:
        """
        Create a Tinybird datasource via the API.

        schema should be in Tinybird column format, e.g.:
        "event_id String, timestamp DateTime, url String"
        """
        client = await self._get_client()
        resp = await client.post(
            self.config.datasources_url,
            data={"name": name, "schema": schema},
            headers={
                "Authorization": f"Bearer {self.config.token}",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        resp.raise_for_status()
        return resp.json()
