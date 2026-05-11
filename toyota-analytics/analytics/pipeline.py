"""
Real-time analytics pipeline connecting the scraper to Tinybird.

Consumes events from the asyncio.Queue produced by the scraper
and streams them to Tinybird for real-time analytics.
"""

from __future__ import annotations

import asyncio
import logging

from pydantic import BaseModel

from analytics.tinybird_client import TinybirdClient
from config import AppConfig

logger = logging.getLogger(__name__)


class AnalyticsPipeline:
    """
    Bridges the scraper event queue to Tinybird ingestion.

    Runs as an async consumer that reads events from the queue,
    sends them to Tinybird in batches, and periodically flushes
    remaining events.
    """

    def __init__(
        self,
        config: AppConfig,
        event_queue: asyncio.Queue,
        batch_size: int = 100,
    ):
        self.config = config
        self.event_queue = event_queue
        self.tinybird = TinybirdClient(config.tinybird, batch_size=batch_size)
        self._running = False
        self._events_processed = 0

    async def start(self) -> None:
        """Start consuming events from the queue."""
        self._running = True
        logger.info("Analytics pipeline started")

        flush_task = asyncio.create_task(self._periodic_flush())

        try:
            while self._running:
                try:
                    event = await asyncio.wait_for(
                        self.event_queue.get(), timeout=5.0
                    )
                except asyncio.TimeoutError:
                    continue

                if isinstance(event, BaseModel):
                    await self.tinybird.send_event(event)
                    self._events_processed += 1

                    if self._events_processed % 100 == 0:
                        logger.info(
                            "Pipeline processed %d events", self._events_processed
                        )

                self.event_queue.task_done()
        finally:
            flush_task.cancel()
            await self.tinybird.flush_all()
            await self.tinybird.close()
            logger.info(
                "Pipeline stopped. Total events processed: %d",
                self._events_processed,
            )

    async def stop(self) -> None:
        """Signal the pipeline to stop after draining the queue."""
        self._running = False

    async def _periodic_flush(self) -> None:
        """Flush Tinybird buffers periodically to avoid data lag."""
        while self._running:
            await asyncio.sleep(10)
            try:
                await self.tinybird.flush_all()
            except Exception:
                logger.exception("Error during periodic flush")

    @property
    def events_processed(self) -> int:
        return self._events_processed


async def setup_tinybird_datasources(config: AppConfig) -> None:
    """
    Create all required Tinybird datasources if they don't exist.

    Idempotent -- safe to call on every startup.
    """
    client = TinybirdClient(config.tinybird)

    schemas = {
        "page_views": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "url String, status_code UInt16, response_time_ms Float32, "
            "content_length UInt32, title String, meta_description String, "
            "canonical_url String, depth UInt8, parent_url String, "
            "content_hash String, session_id String"
        ),
        "navigation_events": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "source_url String, target_url String, link_text String, "
            "link_type String, nav_section String, session_id String"
        ),
        "page_performance": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "url String, ttfb_ms Float32, total_load_ms Float32, "
            "content_size_bytes UInt32, num_images UInt16, num_scripts UInt16, "
            "num_stylesheets UInt16, num_internal_links UInt16, "
            "num_external_links UInt16, has_structured_data UInt8, "
            "session_id String"
        ),
        "vehicle_listings": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "url String, vehicle_name String, vehicle_model String, "
            "vehicle_year String, starting_price String, vehicle_type String, "
            "image_url String, session_id String"
        ),
        "user_journeys": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "session_id String, journey_id String, step_number UInt16, "
            "url String, page_category String, action String, "
            "element String, time_on_page_ms Float32, previous_url String"
        ),
        "content_changes": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "url String, change_type String, field_changed String, "
            "old_value String, new_value String, session_id String"
        ),
        "sitemap_updates": (
            "event_id String, event_type String, timestamp DateTime64(3), "
            "sitemap_url String, page_url String, last_modified Nullable(String), "
            "change_frequency String, priority Float32, session_id String"
        ),
    }

    for name, schema in schemas.items():
        try:
            await client.create_datasource(name, schema)
            logger.info("Created datasource: %s", name)
        except Exception as exc:
            # Datasource may already exist
            logger.info("Datasource %s: %s", name, exc)

    await client.close()
