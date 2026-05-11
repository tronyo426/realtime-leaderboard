"""Tests for analytics data models."""

from analytics.data_models import (
    ContentChangeEvent,
    EventType,
    NavigationEvent,
    PagePerformanceEvent,
    PageViewEvent,
    SitemapEvent,
    UserJourneyEvent,
    VehicleListingEvent,
)


class TestPageViewEvent:
    def test_defaults(self):
        event = PageViewEvent(url="https://www.toyota.com/", status_code=200, response_time_ms=150.0)
        assert event.url == "https://www.toyota.com/"
        assert event.status_code == 200
        assert event.event_type == EventType.PAGE_VIEW
        assert event.event_id  # UUID generated
        assert event.timestamp  # Timestamp generated

    def test_full_fields(self):
        event = PageViewEvent(
            url="https://www.toyota.com/camry",
            status_code=200,
            response_time_ms=250.0,
            content_length=50000,
            title="Toyota Camry",
            meta_description="The all-new Camry",
            canonical_url="https://www.toyota.com/camry",
            depth=1,
            parent_url="https://www.toyota.com/",
            content_hash="abc123",
            session_id="sess-1",
        )
        assert event.title == "Toyota Camry"
        assert event.depth == 1
        assert event.content_hash == "abc123"


class TestNavigationEvent:
    def test_defaults(self):
        event = NavigationEvent(
            source_url="https://www.toyota.com/",
            target_url="https://www.toyota.com/camry",
        )
        assert event.link_type == "internal"
        assert event.event_type == EventType.NAVIGATION

    def test_external_link(self):
        event = NavigationEvent(
            source_url="https://www.toyota.com/",
            target_url="https://example.com",
            link_type="external",
            nav_section="footer",
        )
        assert event.link_type == "external"
        assert event.nav_section == "footer"


class TestPagePerformanceEvent:
    def test_defaults(self):
        event = PagePerformanceEvent(url="https://www.toyota.com/")
        assert event.ttfb_ms == 0.0
        assert event.num_images == 0
        assert event.has_structured_data is False

    def test_with_metrics(self):
        event = PagePerformanceEvent(
            url="https://www.toyota.com/",
            ttfb_ms=120.5,
            total_load_ms=450.0,
            content_size_bytes=100000,
            num_images=15,
            num_scripts=8,
            num_stylesheets=3,
            num_internal_links=42,
            num_external_links=5,
            has_structured_data=True,
        )
        assert event.ttfb_ms == 120.5
        assert event.num_images == 15
        assert event.has_structured_data is True


class TestVehicleListingEvent:
    def test_vehicle(self):
        event = VehicleListingEvent(
            url="https://www.toyota.com/camry",
            vehicle_name="Camry",
            vehicle_model="SE",
            vehicle_year="2025",
            starting_price="$28,855",
            vehicle_type="sedan",
        )
        assert event.vehicle_name == "Camry"
        assert event.starting_price == "$28,855"
        assert event.event_type == EventType.VEHICLE_LISTING


class TestUserJourneyEvent:
    def test_journey_step(self):
        event = UserJourneyEvent(
            session_id="sess-1",
            journey_id="journey-1",
            step_number=1,
            url="https://www.toyota.com/",
            page_category="home",
            action="view",
        )
        assert event.step_number == 1
        assert event.page_category == "home"
        assert event.event_type == EventType.USER_JOURNEY_STEP


class TestContentChangeEvent:
    def test_change(self):
        event = ContentChangeEvent(
            url="https://www.toyota.com/camry",
            change_type="modified",
            field_changed="title",
            old_value="Camry 2024",
            new_value="Camry 2025",
        )
        assert event.change_type == "modified"
        assert event.event_type == EventType.CONTENT_CHANGE


class TestSitemapEvent:
    def test_sitemap(self):
        event = SitemapEvent(
            sitemap_url="https://www.toyota.com/sitemap.xml",
            page_url="https://www.toyota.com/camry",
            last_modified="2025-01-15",
            change_frequency="weekly",
            priority=0.8,
        )
        assert event.priority == 0.8
        assert event.change_frequency == "weekly"
