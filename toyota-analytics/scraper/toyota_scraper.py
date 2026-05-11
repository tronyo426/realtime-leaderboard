"""
Async web scraper for Toyota.com using asyncio.Queue and aiohttp.

Implements a breadth-first crawl of the Toyota website, collecting
page content, navigation structure, performance metrics, and vehicle
listings. All discovered URLs are managed through an asyncio.Queue
for controlled concurrent scraping.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
import uuid
from typing import Optional
from urllib.parse import urljoin, urlparse

import aiohttp
from bs4 import BeautifulSoup

from analytics.data_models import (
    ContentChangeEvent,
    NavigationEvent,
    PagePerformanceEvent,
    PageViewEvent,
    UserJourneyEvent,
    VehicleListingEvent,
)
from config import ScraperConfig

logger = logging.getLogger(__name__)


class ToyotaScraper:
    """
    Asynchronous web scraper for toyota.com.

    Uses asyncio.Queue to manage URL discovery and crawling,
    with configurable concurrency, depth limits, and rate limiting.
    """

    def __init__(self, config: ScraperConfig, event_queue: asyncio.Queue):
        self.config = config
        self.event_queue = event_queue
        self.visited: set[str] = set()
        self.content_hashes: dict[str, str] = {}
        self.url_queue: asyncio.Queue = asyncio.Queue()
        self.session_id = str(uuid.uuid4())
        self.base_domain = urlparse(config.target_url).netloc
        self._semaphore = asyncio.Semaphore(config.max_concurrent)

    def _is_same_domain(self, url: str) -> bool:
        """Check if a URL belongs to the same domain as the target."""
        parsed = urlparse(url)
        return parsed.netloc == self.base_domain or parsed.netloc == ""

    def _normalize_url(self, url: str, base_url: str) -> Optional[str]:
        """Normalize and validate a URL relative to a base."""
        if not url or url.startswith(("#", "javascript:", "mailto:", "tel:")):
            return None

        absolute = urljoin(base_url, url)
        parsed = urlparse(absolute)

        # Only HTTP(S) schemes
        if parsed.scheme not in ("http", "https"):
            return None

        # Strip fragments and trailing slashes for dedup
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if parsed.query:
            normalized += f"?{parsed.query}"

        return normalized.rstrip("/")

    def _classify_link(self, url: str) -> str:
        """Classify a link as internal, external, or anchor."""
        if url.startswith("#"):
            return "anchor"
        if self._is_same_domain(url):
            return "internal"
        return "external"

    def _detect_nav_section(self, tag) -> str:
        """Detect which navigation section a link belongs to."""
        parent = tag.parent
        while parent:
            tag_name = parent.name or ""
            classes = " ".join(parent.get("class", []))
            tag_id = parent.get("id", "")
            combined = f"{tag_name} {classes} {tag_id}".lower()

            if "header" in combined or "nav" in combined:
                return "header"
            if "footer" in combined:
                return "footer"
            if "sidebar" in combined or "aside" in combined:
                return "sidebar"
            parent = parent.parent

        return "content"

    def _categorize_page(self, url: str, title: str) -> str:
        """Categorize a page based on URL patterns and title."""
        url_lower = url.lower()
        title_lower = title.lower()

        if url_lower.rstrip("/") == self.config.target_url.rstrip("/"):
            return "home"
        if any(k in url_lower for k in ("/build", "/configurator", "/customize")):
            return "build"
        if any(k in url_lower for k in ("/dealer", "/find-a-dealer")):
            return "dealer"
        if any(
            k in url_lower for k in ("/finance", "/payment", "/offers", "/incentives")
        ):
            return "finance"
        if any(k in url_lower for k in ("/owners", "/service", "/maintenance")):
            return "owners"
        if any(
            k in url_lower
            for k in (
                "/camry", "/corolla", "/rav4", "/highlander", "/tacoma",
                "/tundra", "/4runner", "/supra", "/gr86", "/prius",
                "/sienna", "/venza", "/crown", "/sequoia", "/land-cruiser",
                "/bz4x", "/grand-highlander",
            )
        ):
            return "model"
        if any(k in title_lower for k in ("sedan", "suv", "truck", "hybrid", "ev")):
            return "model"

        return "other"

    async def _fetch_page(
        self, session: aiohttp.ClientSession, url: str
    ) -> Optional[tuple[str, int, float, int]]:
        """Fetch a page and return (html, status, response_time_ms, size)."""
        async with self._semaphore:
            try:
                start = time.monotonic()
                async with session.get(
                    url, timeout=aiohttp.ClientTimeout(total=self.config.request_timeout)
                ) as resp:
                    html = await resp.text()
                    elapsed = (time.monotonic() - start) * 1000
                    return html, resp.status, elapsed, len(html.encode())
            except asyncio.TimeoutError:
                logger.warning("Timeout fetching %s", url)
                return None
            except aiohttp.ClientError as exc:
                logger.warning("Error fetching %s: %s", url, exc)
                return None

    def _extract_metadata(self, soup: BeautifulSoup) -> dict:
        """Extract page metadata from HTML."""
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        meta_desc = ""
        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag:
            meta_desc = desc_tag.get("content", "")

        canonical = ""
        canonical_tag = soup.find("link", attrs={"rel": "canonical"})
        if canonical_tag:
            canonical = canonical_tag.get("href", "")

        return {
            "title": title,
            "meta_description": meta_desc,
            "canonical_url": canonical,
        }

    def _extract_performance_metrics(
        self, soup: BeautifulSoup, url: str, response_time_ms: float, content_size: int
    ) -> PagePerformanceEvent:
        """Extract performance-related metrics from the page."""
        images = soup.find_all("img")
        scripts = soup.find_all("script", src=True)
        stylesheets = soup.find_all("link", rel="stylesheet")
        internal_links = [
            a for a in soup.find_all("a", href=True)
            if self._is_same_domain(a["href"])
        ]
        external_links = [
            a for a in soup.find_all("a", href=True)
            if not self._is_same_domain(a["href"]) and not a["href"].startswith("#")
        ]
        structured = bool(
            soup.find("script", attrs={"type": "application/ld+json"})
        )

        return PagePerformanceEvent(
            url=url,
            ttfb_ms=response_time_ms * 0.3,  # Approximate TTFB
            total_load_ms=response_time_ms,
            content_size_bytes=content_size,
            num_images=len(images),
            num_scripts=len(scripts),
            num_stylesheets=len(stylesheets),
            num_internal_links=len(internal_links),
            num_external_links=len(external_links),
            has_structured_data=structured,
            session_id=self.session_id,
        )

    def _extract_vehicle_listings(
        self, soup: BeautifulSoup, url: str
    ) -> list[VehicleListingEvent]:
        """Extract vehicle listing data from model pages."""
        vehicles: list[VehicleListingEvent] = []

        # Look for structured data first
        import json

        for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
            try:
                data = json.loads(script.string or "{}")
                if isinstance(data, dict) and data.get("@type") in (
                    "Product", "Car", "Vehicle",
                ):
                    vehicles.append(
                        VehicleListingEvent(
                            url=url,
                            vehicle_name=data.get("name", ""),
                            vehicle_model=data.get("model", ""),
                            starting_price=str(
                                data.get("offers", {}).get("price", "")
                            ),
                            session_id=self.session_id,
                        )
                    )
            except (json.JSONDecodeError, AttributeError):
                continue

        # Fallback: look for vehicle cards/sections in HTML
        for card in soup.find_all(
            ["div", "section", "article"],
            class_=lambda c: c and any(
                k in str(c).lower()
                for k in ("vehicle", "model", "car-card", "product")
            ),
        ):
            name_el = card.find(["h1", "h2", "h3", "h4"])
            price_el = card.find(
                class_=lambda c: c and "price" in str(c).lower()
            )
            img_el = card.find("img")
            type_el = card.find(
                class_=lambda c: c and "type" in str(c).lower()
            )

            if name_el:
                vehicles.append(
                    VehicleListingEvent(
                        url=url,
                        vehicle_name=name_el.get_text(strip=True),
                        starting_price=(
                            price_el.get_text(strip=True) if price_el else ""
                        ),
                        image_url=img_el.get("src", "") if img_el else "",
                        vehicle_type=(
                            type_el.get_text(strip=True) if type_el else ""
                        ),
                        session_id=self.session_id,
                    )
                )

        return vehicles

    def _extract_links(
        self, soup: BeautifulSoup, current_url: str
    ) -> list[NavigationEvent]:
        """Extract all links and produce NavigationEvent objects."""
        events: list[NavigationEvent] = []
        seen_targets: set[str] = set()

        for anchor in soup.find_all("a", href=True):
            href = anchor["href"]
            normalized = self._normalize_url(href, current_url)
            if not normalized or normalized in seen_targets:
                continue

            seen_targets.add(normalized)
            link_type = self._classify_link(href)
            nav_section = self._detect_nav_section(anchor)
            link_text = anchor.get_text(strip=True)[:200]

            events.append(
                NavigationEvent(
                    source_url=current_url,
                    target_url=normalized,
                    link_text=link_text,
                    link_type=link_type,
                    nav_section=nav_section,
                    session_id=self.session_id,
                )
            )

        return events

    def _detect_content_changes(
        self, url: str, content_hash: str
    ) -> Optional[ContentChangeEvent]:
        """Detect if page content has changed since last scrape."""
        previous = self.content_hashes.get(url)
        self.content_hashes[url] = content_hash

        if previous and previous != content_hash:
            return ContentChangeEvent(
                url=url,
                change_type="modified",
                field_changed="content",
                old_value=previous[:64],
                new_value=content_hash[:64],
                session_id=self.session_id,
            )
        return None

    async def _process_page(
        self,
        session: aiohttp.ClientSession,
        url: str,
        depth: int,
        parent_url: str,
    ) -> None:
        """Process a single page: fetch, parse, extract events, enqueue children."""
        if url in self.visited:
            return
        self.visited.add(url)

        result = await self._fetch_page(session, url)
        if result is None:
            return

        html, status, response_time_ms, content_size = result
        content_hash = hashlib.sha256(html.encode()).hexdigest()

        soup = BeautifulSoup(html, "lxml")
        meta = self._extract_metadata(soup)

        # -- Page view event --
        page_view = PageViewEvent(
            url=url,
            status_code=status,
            response_time_ms=round(response_time_ms, 2),
            content_length=content_size,
            title=meta["title"],
            meta_description=meta["meta_description"],
            canonical_url=meta["canonical_url"],
            depth=depth,
            parent_url=parent_url,
            content_hash=content_hash,
            session_id=self.session_id,
        )
        await self.event_queue.put(page_view)

        # -- Performance event --
        perf = self._extract_performance_metrics(
            soup, url, response_time_ms, content_size
        )
        await self.event_queue.put(perf)

        # -- Navigation events + child URL discovery --
        nav_events = self._extract_links(soup, url)
        for nav in nav_events:
            await self.event_queue.put(nav)

            # Queue internal links for further crawling
            if (
                nav.link_type == "internal"
                and nav.target_url not in self.visited
                and depth < self.config.max_depth
            ):
                await self.url_queue.put((nav.target_url, depth + 1, url))

        # -- Vehicle listings --
        page_category = self._categorize_page(url, meta["title"])
        if page_category == "model":
            vehicles = self._extract_vehicle_listings(soup, url)
            for v in vehicles:
                await self.event_queue.put(v)

        # -- Content change detection --
        change = self._detect_content_changes(url, content_hash)
        if change:
            await self.event_queue.put(change)

        # -- User journey step --
        journey_event = UserJourneyEvent(
            session_id=self.session_id,
            journey_id=self.session_id,
            step_number=len(self.visited),
            url=url,
            page_category=page_category,
            action="view",
            time_on_page_ms=round(response_time_ms, 2),
            previous_url=parent_url,
        )
        await self.event_queue.put(journey_event)

        logger.info(
            "Scraped %s (depth=%d, status=%d, %.0fms)",
            url, depth, status, response_time_ms,
        )

    async def _worker(self, session: aiohttp.ClientSession) -> None:
        """Worker coroutine that pulls URLs from the queue and processes them."""
        while True:
            try:
                url, depth, parent = await asyncio.wait_for(
                    self.url_queue.get(), timeout=10.0
                )
            except asyncio.TimeoutError:
                break

            try:
                await self._process_page(session, url, depth, parent)
            except Exception:
                logger.exception("Error processing %s", url)
            finally:
                self.url_queue.task_done()

    async def crawl(self) -> None:
        """
        Start the crawl from the target URL.

        Seeds the queue with the root URL and spawns concurrent workers.
        All analytics events are pushed to self.event_queue for downstream
        consumption by the Tinybird pipeline.
        """
        logger.info(
            "Starting crawl of %s (max_depth=%d, concurrency=%d)",
            self.config.target_url,
            self.config.max_depth,
            self.config.max_concurrent,
        )

        self.session_id = str(uuid.uuid4())

        # Seed the queue
        await self.url_queue.put((self.config.target_url, 0, ""))

        headers = {"User-Agent": self.config.user_agent}
        connector = aiohttp.TCPConnector(limit=self.config.max_concurrent)

        async with aiohttp.ClientSession(
            headers=headers,
            connector=connector,
            max_line_size=32768,
            max_field_size=32768,
        ) as session:
            workers = [
                asyncio.create_task(self._worker(session))
                for _ in range(self.config.max_concurrent)
            ]
            await self.url_queue.join()

            # Cancel remaining workers
            for w in workers:
                w.cancel()
            await asyncio.gather(*workers, return_exceptions=True)

        logger.info(
            "Crawl complete. Visited %d pages in session %s",
            len(self.visited),
            self.session_id,
        )

    async def crawl_continuous(self) -> None:
        """Run crawl repeatedly at the configured interval."""
        while True:
            self.visited.clear()
            await self.crawl()
            logger.info(
                "Sleeping %d seconds before next crawl...",
                self.config.scrape_interval,
            )
            await asyncio.sleep(self.config.scrape_interval)
