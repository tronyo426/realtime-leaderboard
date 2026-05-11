"""
Modal serverless application for Toyota website analytics.

Deploys the scraper and analytics pipeline as scheduled Modal functions
that run on a configurable cadence. Uses Modal's built-in secrets
management for API keys.
"""

from __future__ import annotations

import modal

app = modal.App("toyota-website-analytics")

# Container image with all dependencies
analytics_image = modal.Image.debian_slim(python_version="3.11").pip_install(
    "aiohttp>=3.9.0",
    "beautifulsoup4>=4.12.0",
    "lxml>=5.0.0",
    "pydantic>=2.5.0",
    "httpx>=0.27.0",
    "python-dotenv>=1.0.0",
    "structlog>=23.2.0",
    "tenacity>=8.2.0",
)


@app.function(
    image=analytics_image,
    secrets=[modal.Secret.from_name("toyota-analytics-secrets")],
    timeout=600,
    schedule=modal.Cron("*/5 * * * *"),  # Every 5 minutes
)
async def scheduled_scrape():
    """
    Scheduled scraping job that runs every 5 minutes.

    Crawls toyota.com and streams all analytics events to Tinybird
    in real time via the analytics pipeline.
    """
    import asyncio
    import logging
    import sys

    # Add the app directory to the path so imports work in Modal
    sys.path.insert(0, "/root")

    from analytics.pipeline import AnalyticsPipeline, setup_tinybird_datasources
    from config import get_config
    from scraper.toyota_scraper import ToyotaScraper

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger("modal_app")

    config = get_config()

    # Ensure datasources exist
    await setup_tinybird_datasources(config)

    # Set up the event queue, scraper, and pipeline
    event_queue = asyncio.Queue(maxsize=10_000)
    scraper = ToyotaScraper(config.scraper, event_queue)
    pipeline = AnalyticsPipeline(config, event_queue, batch_size=50)

    # Run scraper and pipeline concurrently
    pipeline_task = asyncio.create_task(pipeline.start())

    try:
        await scraper.crawl()
        # Wait for queue to drain
        await event_queue.join()
    finally:
        await pipeline.stop()
        # Give pipeline time to flush
        await asyncio.sleep(2)
        pipeline_task.cancel()

    logger.info(
        "Scheduled scrape complete. Events processed: %d",
        pipeline.events_processed,
    )

    return {
        "pages_visited": len(scraper.visited),
        "events_processed": pipeline.events_processed,
        "session_id": scraper.session_id,
    }


@app.function(
    image=analytics_image,
    secrets=[modal.Secret.from_name("toyota-analytics-secrets")],
    timeout=300,
)
async def run_query(sql: str) -> dict:
    """
    Run an ad-hoc SQL query against Tinybird.

    Useful for on-demand analytics queries from the Modal dashboard.
    """
    import sys

    sys.path.insert(0, "/root")

    from analytics.tinybird_client import TinybirdClient
    from config import get_config

    config = get_config()
    client = TinybirdClient(config.tinybird)

    try:
        return await client.query(sql)
    finally:
        await client.close()


@app.function(
    image=analytics_image,
    secrets=[modal.Secret.from_name("toyota-analytics-secrets")],
    timeout=120,
)
async def get_dashboard_data() -> dict:
    """
    Fetch a snapshot of key dashboard metrics from Tinybird pipes.

    Returns aggregated data for the real-time analytics dashboard.
    """
    import sys

    sys.path.insert(0, "/root")

    from analytics.tinybird_client import TinybirdClient
    from config import get_config

    config = get_config()
    client = TinybirdClient(config.tinybird)

    try:
        results = {}

        pipes = [
            "top_pages",
            "real_time_stats",
            "user_flow_analysis",
            "vehicle_popularity",
            "performance_overview",
            "content_change_feed",
        ]

        for pipe in pipes:
            try:
                results[pipe] = await client.get_pipe(pipe)
            except Exception as exc:
                results[pipe] = {"error": str(exc)}

        return results
    finally:
        await client.close()


@app.function(
    image=analytics_image,
    secrets=[modal.Secret.from_name("toyota-analytics-secrets")],
    timeout=60,
)
async def setup_datasources() -> dict:
    """One-time setup: create all Tinybird datasources."""
    import sys

    sys.path.insert(0, "/root")

    from analytics.pipeline import setup_tinybird_datasources
    from config import get_config

    config = get_config()
    await setup_tinybird_datasources(config)
    return {"status": "datasources created"}


@app.local_entrypoint()
def main():
    """Local entrypoint for testing Modal functions."""
    import json

    print("Running scheduled scrape...")
    result = scheduled_scrape.remote()
    print(json.dumps(result, indent=2))
