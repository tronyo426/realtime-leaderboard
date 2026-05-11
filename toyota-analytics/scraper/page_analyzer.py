"""
Page content analyzer for deeper Toyota website analytics.

Provides utility functions to extract structured insights from
scraped HTML: sitemap parsing, robots.txt analysis, and
content structure scoring.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from typing import Optional
from urllib.parse import urljoin

import aiohttp

from analytics.data_models import SitemapEvent

logger = logging.getLogger(__name__)


async def fetch_robots_txt(
    session: aiohttp.ClientSession, base_url: str
) -> dict:
    """Parse robots.txt and return directives as a dict."""
    url = urljoin(base_url, "/robots.txt")
    try:
        async with session.get(url) as resp:
            if resp.status != 200:
                return {}
            text = await resp.text()
    except aiohttp.ClientError:
        return {}

    directives: dict = {"sitemaps": [], "disallow": [], "allow": []}
    for line in text.splitlines():
        line = line.strip()
        if line.lower().startswith("sitemap:"):
            directives["sitemaps"].append(line.split(":", 1)[1].strip())
        elif line.lower().startswith("disallow:"):
            directives["disallow"].append(line.split(":", 1)[1].strip())
        elif line.lower().startswith("allow:"):
            directives["allow"].append(line.split(":", 1)[1].strip())

    return directives


async def parse_sitemap(
    session: aiohttp.ClientSession,
    sitemap_url: str,
    session_id: str,
    max_urls: int = 500,
) -> list[SitemapEvent]:
    """
    Parse an XML sitemap and return SitemapEvent objects.

    Handles both sitemap index files and regular sitemaps.
    """
    events: list[SitemapEvent] = []

    try:
        async with session.get(sitemap_url) as resp:
            if resp.status != 200:
                logger.warning(
                    "Sitemap returned status %d: %s", resp.status, sitemap_url
                )
                return events
            xml_text = await resp.text()
    except aiohttp.ClientError as exc:
        logger.warning("Error fetching sitemap %s: %s", sitemap_url, exc)
        return events

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        logger.warning("Failed to parse sitemap XML: %s", sitemap_url)
        return events

    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}

    # Check for sitemap index
    sitemap_refs = root.findall(".//sm:sitemap/sm:loc", ns)
    if sitemap_refs:
        for ref in sitemap_refs[:10]:  # Limit child sitemaps
            child_events = await parse_sitemap(
                session, ref.text or "", session_id, max_urls
            )
            events.extend(child_events)
            if len(events) >= max_urls:
                break
        return events[:max_urls]

    # Parse regular sitemap
    for url_el in root.findall(".//sm:url", ns):
        if len(events) >= max_urls:
            break

        loc = url_el.find("sm:loc", ns)
        lastmod = url_el.find("sm:lastmod", ns)
        changefreq = url_el.find("sm:changefreq", ns)
        priority = url_el.find("sm:priority", ns)

        if loc is not None and loc.text:
            events.append(
                SitemapEvent(
                    sitemap_url=sitemap_url,
                    page_url=loc.text,
                    last_modified=lastmod.text if lastmod is not None else None,
                    change_frequency=(
                        changefreq.text if changefreq is not None else ""
                    ),
                    priority=float(priority.text) if priority is not None else 0.0,
                    session_id=session_id,
                )
            )

    return events


def compute_content_score(
    num_images: int,
    num_internal_links: int,
    has_structured_data: bool,
    content_size: int,
    response_time_ms: float,
) -> float:
    """
    Compute a simple content quality score (0-100) for a page.

    Weights:
    - Content richness (images, links, structured data)
    - Page performance (size, response time)
    """
    score = 0.0

    # Content richness (up to 50 points)
    score += min(num_images * 3, 15)
    score += min(num_internal_links * 1, 15)
    score += 10 if has_structured_data else 0
    score += min(content_size / 5000, 10)

    # Performance (up to 50 points)
    if response_time_ms < 500:
        score += 25
    elif response_time_ms < 1000:
        score += 20
    elif response_time_ms < 2000:
        score += 10
    else:
        score += 5

    if content_size < 500_000:
        score += 25
    elif content_size < 1_000_000:
        score += 15
    else:
        score += 5

    return min(score, 100.0)
