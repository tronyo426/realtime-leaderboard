"""
Main entry point for Toyota Website Analytics.

Runs the end-to-end pipeline locally:
1. Sets up Tinybird datasources
2. Starts the analytics pipeline consumer
3. Launches the async scraper
4. Streams all events to Tinybird in real time

Usage:
    python main.py                    # Single crawl
    python main.py --continuous       # Continuous crawling
    python main.py --setup-only       # Only create Tinybird datasources
    python main.py --query "SELECT count() FROM page_views"
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys

from analytics.pipeline import AnalyticsPipeline, setup_tinybird_datasources
from analytics.tinybird_client import TinybirdClient
from config import get_config
from scraper.toyota_scraper import ToyotaScraper

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("toyota-analytics")


async def run_single_crawl() -> None:
    """Run a single crawl and stream events to Tinybird."""
    config = get_config()

    logger.info("Setting up Tinybird datasources...")
    await setup_tinybird_datasources(config)

    event_queue: asyncio.Queue = asyncio.Queue(maxsize=10_000)
    scraper = ToyotaScraper(config.scraper, event_queue)
    pipeline = AnalyticsPipeline(config, event_queue, batch_size=50)

    pipeline_task = asyncio.create_task(pipeline.start())

    try:
        await scraper.crawl()
        # Wait for all events to be processed
        await event_queue.join()
    finally:
        await pipeline.stop()
        await asyncio.sleep(2)
        pipeline_task.cancel()

    logger.info(
        "Crawl complete. Pages: %d, Events: %d",
        len(scraper.visited),
        pipeline.events_processed,
    )


async def run_continuous() -> None:
    """Run continuous crawling with periodic Tinybird streaming."""
    config = get_config()

    logger.info("Setting up Tinybird datasources...")
    await setup_tinybird_datasources(config)

    event_queue: asyncio.Queue = asyncio.Queue(maxsize=10_000)
    scraper = ToyotaScraper(config.scraper, event_queue)
    pipeline = AnalyticsPipeline(config, event_queue, batch_size=50)

    pipeline_task = asyncio.create_task(pipeline.start())

    try:
        await scraper.crawl_continuous()
    except KeyboardInterrupt:
        logger.info("Stopping continuous crawl...")
    finally:
        await pipeline.stop()
        await asyncio.sleep(2)
        pipeline_task.cancel()


async def run_setup() -> None:
    """Create all Tinybird datasources."""
    config = get_config()
    await setup_tinybird_datasources(config)
    logger.info("Tinybird datasources created successfully.")


async def run_query(sql: str) -> None:
    """Run an ad-hoc query against Tinybird."""
    config = get_config()
    client = TinybirdClient(config.tinybird)
    try:
        result = await client.query(sql)
        print(json.dumps(result, indent=2))
    finally:
        await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Toyota Website Analytics - Real-time scraping and analytics pipeline"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run continuous crawling at configured intervals",
    )
    parser.add_argument(
        "--setup-only",
        action="store_true",
        help="Only create Tinybird datasources without crawling",
    )
    parser.add_argument(
        "--query",
        type=str,
        help="Run a SQL query against Tinybird",
    )
    args = parser.parse_args()

    if args.setup_only:
        asyncio.run(run_setup())
    elif args.query:
        asyncio.run(run_query(args.query))
    elif args.continuous:
        asyncio.run(run_continuous())
    else:
        asyncio.run(run_single_crawl())


if __name__ == "__main__":
    main()
