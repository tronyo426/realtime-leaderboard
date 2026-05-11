"""
Data models for Toyota website analytics events.

Defines the schema for all analytics events sent to Tinybird,
covering page views, navigation, performance, content, and user journeys.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Types of analytics events tracked."""

    PAGE_VIEW = "page_view"
    NAVIGATION = "navigation"
    PAGE_PERFORMANCE = "page_performance"
    CONTENT_CHANGE = "content_change"
    LINK_DISCOVERED = "link_discovered"
    USER_JOURNEY_STEP = "user_journey_step"
    VEHICLE_LISTING = "vehicle_listing"
    PRICE_CHANGE = "price_change"
    SITEMAP_UPDATE = "sitemap_update"


class PageViewEvent(BaseModel):
    """Tracks each page scraped from the website."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.PAGE_VIEW)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    url: str
    status_code: int
    response_time_ms: float
    content_length: int = 0
    title: str = ""
    meta_description: str = ""
    canonical_url: str = ""
    depth: int = 0
    parent_url: str = ""
    content_hash: str = ""
    session_id: str = ""


class NavigationEvent(BaseModel):
    """Tracks navigation structure and internal link relationships."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.NAVIGATION)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    source_url: str
    target_url: str
    link_text: str = ""
    link_type: str = "internal"  # internal, external, anchor
    nav_section: str = ""  # header, footer, sidebar, content
    session_id: str = ""


class PagePerformanceEvent(BaseModel):
    """Tracks page performance metrics."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.PAGE_PERFORMANCE)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    url: str
    ttfb_ms: float = 0.0  # Time to first byte
    total_load_ms: float = 0.0
    content_size_bytes: int = 0
    num_images: int = 0
    num_scripts: int = 0
    num_stylesheets: int = 0
    num_internal_links: int = 0
    num_external_links: int = 0
    has_structured_data: bool = False
    session_id: str = ""


class VehicleListingEvent(BaseModel):
    """Tracks vehicle listings found on the website."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.VEHICLE_LISTING)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    url: str
    vehicle_name: str = ""
    vehicle_model: str = ""
    vehicle_year: str = ""
    starting_price: str = ""
    vehicle_type: str = ""  # sedan, suv, truck, hybrid, electric
    image_url: str = ""
    session_id: str = ""


class UserJourneyEvent(BaseModel):
    """Tracks simulated user journey steps through the site."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.USER_JOURNEY_STEP)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    session_id: str
    journey_id: str
    step_number: int
    url: str
    page_category: str = ""  # home, model, build, dealer, finance
    action: str = ""  # view, click, scroll, navigate
    element: str = ""
    time_on_page_ms: float = 0.0
    previous_url: str = ""


class ContentChangeEvent(BaseModel):
    """Tracks content changes detected between scraping sessions."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.CONTENT_CHANGE)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    url: str
    change_type: str = ""  # added, modified, removed
    field_changed: str = ""  # title, price, description, image
    old_value: str = ""
    new_value: str = ""
    session_id: str = ""


class SitemapEvent(BaseModel):
    """Tracks sitemap structure and updates."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str = Field(default=EventType.SITEMAP_UPDATE)
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    sitemap_url: str
    page_url: str
    last_modified: Optional[str] = None
    change_frequency: str = ""
    priority: float = 0.0
    session_id: str = ""
