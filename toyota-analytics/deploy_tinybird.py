"""
Deploy datasources and pipes to Tinybird workspace.

For Tinybird Forward workspaces, datasources must be created through
Git-based deployments. This script handles both approaches:

1. Direct API creation (Classic workspaces / admin tokens)
2. SQL-based creation (using CREATE TABLE statements)
3. Instructions for Forward workspace Git integration

Usage:
    python deploy_tinybird.py              # Try all methods
    python deploy_tinybird.py --verify     # Just verify connectivity
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("deploy-tinybird")

TINYBIRD_TOKEN = os.environ.get("TINYBIRD_TOKEN", "")
TINYBIRD_URL = os.environ.get("TINYBIRD_URL", "https://api.europe-west2.gcp.tinybird.co")

# SQL CREATE TABLE statements for all datasources
DATASOURCE_SQL = {
    "page_views": """
        CREATE TABLE IF NOT EXISTS page_views (
            event_id String,
            event_type String,
            timestamp String,
            url String,
            status_code UInt16,
            response_time_ms Float32,
            content_length UInt32,
            title String,
            meta_description String,
            canonical_url String,
            depth UInt8,
            parent_url String,
            content_hash String,
            session_id String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, url, session_id)
    """,
    "navigation_events": """
        CREATE TABLE IF NOT EXISTS navigation_events (
            event_id String,
            event_type String,
            timestamp String,
            source_url String,
            target_url String,
            link_text String,
            link_type String,
            nav_section String,
            session_id String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, source_url, target_url)
    """,
    "page_performance": """
        CREATE TABLE IF NOT EXISTS page_performance (
            event_id String,
            event_type String,
            timestamp String,
            url String,
            ttfb_ms Float32,
            total_load_ms Float32,
            content_size_bytes UInt32,
            num_images UInt16,
            num_scripts UInt16,
            num_stylesheets UInt16,
            num_internal_links UInt16,
            num_external_links UInt16,
            has_structured_data UInt8,
            session_id String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, url)
    """,
    "vehicle_listings": """
        CREATE TABLE IF NOT EXISTS vehicle_listings (
            event_id String,
            event_type String,
            timestamp String,
            url String,
            vehicle_name String,
            vehicle_model String,
            vehicle_year String,
            starting_price String,
            vehicle_type String,
            image_url String,
            session_id String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, vehicle_name, vehicle_model)
    """,
    "user_journeys": """
        CREATE TABLE IF NOT EXISTS user_journeys (
            event_id String,
            event_type String,
            timestamp String,
            session_id String,
            journey_id String,
            step_number UInt16,
            url String,
            page_category String,
            action String,
            element String,
            time_on_page_ms Float32,
            previous_url String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, session_id, step_number)
    """,
    "content_changes": """
        CREATE TABLE IF NOT EXISTS content_changes (
            event_id String,
            event_type String,
            timestamp String,
            url String,
            change_type String,
            field_changed String,
            old_value String,
            new_value String,
            session_id String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, url)
    """,
    "sitemap_updates": """
        CREATE TABLE IF NOT EXISTS sitemap_updates (
            event_id String,
            event_type String,
            timestamp String,
            sitemap_url String,
            page_url String,
            last_modified String,
            change_frequency String,
            priority Float32,
            session_id String
        ) ENGINE = MergeTree()
        ORDER BY (timestamp, page_url)
    """,
}


async def verify_connectivity() -> bool:
    """Verify the Tinybird token and connectivity work."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            resp = await client.get(
                f"{TINYBIRD_URL}/v0/sql",
                params={"q": "SELECT 1 as connected"},
                headers={"Authorization": f"Bearer {TINYBIRD_TOKEN}"},
            )
            if resp.status_code == 200:
                logger.info("Tinybird connectivity verified (SQL API works)")
                return True
            else:
                logger.error("SQL API returned status %d: %s", resp.status_code, resp.text[:200])
                return False
        except Exception as exc:
            logger.error("Connection failed: %s", exc)
            return False


async def list_datasources() -> list[str]:
    """List existing datasources in the workspace."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(
            f"{TINYBIRD_URL}/v0/datasources",
            headers={"Authorization": f"Bearer {TINYBIRD_TOKEN}"},
        )
        if resp.status_code == 200:
            data = resp.json()
            ds_list = data.get("datasources", [])
            names = [ds.get("name", "") for ds in ds_list]
            return names
        return []


async def create_via_sql():
    """Try creating datasources using SQL CREATE TABLE statements."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        for name, sql in DATASOURCE_SQL.items():
            logger.info("Creating %s via SQL...", name)
            try:
                resp = await client.get(
                    f"{TINYBIRD_URL}/v0/sql",
                    params={"q": sql.strip()},
                    headers={"Authorization": f"Bearer {TINYBIRD_TOKEN}"},
                )
                if resp.status_code == 200:
                    logger.info("  Created: %s", name)
                else:
                    logger.warning("  Status %d: %s", resp.status_code, resp.text[:200])
            except Exception as exc:
                logger.error("  Error creating %s: %s", name, exc)


async def create_via_api():
    """Try creating datasources via the Datasources API (requires admin token)."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        for name, sql in DATASOURCE_SQL.items():
            # Extract column definitions from SQL
            logger.info("Creating %s via API...", name)
            try:
                resp = await client.post(
                    f"{TINYBIRD_URL}/v0/datasources",
                    headers={
                        "Authorization": f"Bearer {TINYBIRD_TOKEN}",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                    data={"name": name, "engine": "MergeTree"},
                )
                if resp.status_code == 200:
                    logger.info("  Created: %s", name)
                elif resp.status_code == 409:
                    logger.info("  Already exists: %s", name)
                else:
                    logger.warning("  Status %d: %s", resp.status_code, resp.text[:200])
            except Exception as exc:
                logger.error("  Error: %s", exc)


async def send_test_event():
    """Send a test event to verify the Events API works."""
    test_event = {
        "event_id": "connectivity-test",
        "event_type": "page_view",
        "timestamp": "2026-01-01T00:00:00",
        "url": "https://www.toyota.com/test",
        "status_code": 200,
        "response_time_ms": 100.0,
        "content_length": 1000,
        "title": "Test",
        "meta_description": "",
        "canonical_url": "",
        "depth": 0,
        "parent_url": "",
        "content_hash": "test",
        "session_id": "test",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{TINYBIRD_URL}/v0/events?name=page_views",
            content=json.dumps(test_event),
            headers={
                "Authorization": f"Bearer {TINYBIRD_TOKEN}",
                "Content-Type": "application/x-ndjson",
            },
        )
        if resp.status_code == 200 or resp.status_code == 202:
            logger.info("Test event sent successfully to page_views")
            return True
        else:
            logger.warning("Test event failed (%d): %s", resp.status_code, resp.text[:200])
            return False


async def main(verify_only: bool = False):
    logger.info("Tinybird Deployment Script")
    logger.info("URL: %s", TINYBIRD_URL)
    logger.info("Token type: %s", "pipe" if TINYBIRD_TOKEN.startswith("p.") else "admin" if TINYBIRD_TOKEN.startswith("a.") else "unknown")

    # Step 1: Verify connectivity
    if not await verify_connectivity():
        logger.error("Cannot connect to Tinybird. Check your token and URL.")
        sys.exit(1)

    if verify_only:
        existing = await list_datasources()
        logger.info("Existing datasources: %s", existing or "(none)")
        return

    # Step 2: Check existing datasources
    existing = await list_datasources()
    logger.info("Existing datasources: %s", existing or "(none)")

    needed = set(DATASOURCE_SQL.keys()) - set(existing)
    if not needed:
        logger.info("All datasources already exist!")
        await send_test_event()
        return

    logger.info("Need to create: %s", sorted(needed))

    # Step 3: Try SQL-based creation
    logger.info("Attempting SQL-based creation...")
    await create_via_sql()

    # Re-check
    existing = await list_datasources()
    still_needed = set(DATASOURCE_SQL.keys()) - set(existing)

    if still_needed:
        # Step 4: Try API-based creation
        logger.info("Attempting API-based creation...")
        await create_via_api()

        existing = await list_datasources()
        still_needed = set(DATASOURCE_SQL.keys()) - set(existing)

    if still_needed:
        logger.warning("")
        logger.warning("=" * 60)
        logger.warning("MANUAL SETUP REQUIRED")
        logger.warning("=" * 60)
        logger.warning("")
        logger.warning("This is a Tinybird Forward workspace. Datasources must")
        logger.warning("be created via Git-based deployment or the Tinybird UI.")
        logger.warning("")
        logger.warning("Options:")
        logger.warning("1. Connect this Git repo to your Tinybird workspace:")
        logger.warning("   - Go to https://app.tinybird.co > Settings > Git")
        logger.warning("   - Connect your GitHub repo")
        logger.warning("   - Point to toyota-analytics/tinybird/ directory")
        logger.warning("   - Tinybird will auto-deploy .datasource and .pipe files")
        logger.warning("")
        logger.warning("2. Use the Tinybird UI to create datasources manually:")
        logger.warning("   - Go to https://app.tinybird.co > Data Sources")
        logger.warning("   - Create each datasource using the schemas in")
        logger.warning("     toyota-analytics/tinybird/datasources/")
        logger.warning("")
        logger.warning("3. Use an admin token (starts with 'a.') instead of")
        logger.warning("   a pipe token (starts with 'p.'):")
        logger.warning("   - Admin tokens have full workspace permissions")
        logger.warning("   - Set TINYBIRD_TOKEN in .env to an admin token")
        logger.warning("")
        logger.warning("Missing datasources: %s", sorted(still_needed))
    else:
        logger.info("All datasources created successfully!")
        await send_test_event()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deploy Tinybird datasources")
    parser.add_argument("--verify", action="store_true", help="Only verify connectivity")
    args = parser.parse_args()
    asyncio.run(main(verify_only=args.verify))
