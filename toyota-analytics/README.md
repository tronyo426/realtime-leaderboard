# Toyota Website Analytics - Real-Time Pipeline

End-to-end real-time website analytics for [toyota.com](https://www.toyota.com/), built with Python asyncio, Tinybird, and Modal.

## Architecture

```
toyota.com  -->  AsyncIO Scraper  -->  asyncio.Queue  -->  Tinybird Pipeline  -->  Real-Time Analytics
                  (aiohttp +             (buffered          (Events API,             (SQL queries,
                   BeautifulSoup)         streaming)          batched NDJSON)          Pipe endpoints)
                        |
                        v
                  Modal Platform
                  (scheduled runs,
                   serverless compute)
```

### Components

| Component | Description |
|---|---|
| **Scraper** (`scraper/toyota_scraper.py`) | Async breadth-first crawler using `asyncio.Queue` + `aiohttp` + `BeautifulSoup` |
| **Page Analyzer** (`scraper/page_analyzer.py`) | Sitemap parser, robots.txt analysis, content scoring |
| **Data Models** (`analytics/data_models.py`) | Pydantic models for all analytics event types |
| **Tinybird Client** (`analytics/tinybird_client.py`) | Batched NDJSON ingestion and SQL/Pipe query client |
| **Pipeline** (`analytics/pipeline.py`) | Async consumer bridging the scraper queue to Tinybird |
| **Modal App** (`modal_app/app.py`) | Serverless scheduled scraping on Modal platform |
| **Tinybird Definitions** (`tinybird/`) | Datasource schemas and analytics pipe definitions |

## Analytics Events Tracked

| Event | What It Captures |
|---|---|
| `page_view` | Every page scraped: URL, status, response time, title, depth |
| `navigation` | Link relationships: source/target, link text, nav section |
| `page_performance` | Load time, TTFB, resource counts (images, scripts, CSS) |
| `vehicle_listing` | Vehicle models found: name, price, type, year |
| `user_journey_step` | Simulated browsing path through the site |
| `content_change` | Changes detected between scraping sessions |
| `sitemap_update` | Sitemap structure and update frequency |

## Tinybird Real-Time Pipes

| Pipe | What It Shows |
|---|---|
| `top_pages` | Most visited pages with response time stats |
| `real_time_stats` | Live dashboard: pages/hour, errors, status distribution |
| `user_flow_analysis` | Journey summaries, category transitions, entry pages |
| `vehicle_popularity` | Vehicle rankings and type distribution |
| `performance_overview` | Slowest pages, hourly trends, resource summary |
| `content_change_feed` | Recent content changes and change frequency by URL |
| `navigation_map` | Top navigation links, section breakdown, external destinations |

## Setup

### 1. Install Dependencies

```bash
cd toyota-analytics
pip install -r requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:
- `TINYBIRD_TOKEN` - Your Tinybird API token
- `TINYBIRD_URL` - Tinybird API base URL
- `MODAL_TOKEN_ID` / `MODAL_TOKEN_SECRET` - Modal platform credentials (for serverless deployment)

### 3. Create Tinybird Datasources

```bash
python main.py --setup-only
```

### 4. Run a Single Crawl

```bash
python main.py
```

### 5. Run Continuous Crawling

```bash
python main.py --continuous
```

### 6. Query Tinybird Directly

```bash
python main.py --query "SELECT url, count() as views FROM page_views GROUP BY url ORDER BY views DESC LIMIT 10"
```

## Deploy to Modal

### Set Up Modal Secrets

```bash
modal secret create toyota-analytics-secrets \
  TINYBIRD_TOKEN=your_token \
  TINYBIRD_URL=https://api.europe-west2.gcp.tinybird.co \
  TARGET_URL=https://www.toyota.com/
```

### Deploy the Scheduled Scraper

```bash
modal deploy modal_app/app.py
```

This creates a cron job that runs every 5 minutes, scraping toyota.com and streaming analytics to Tinybird.

### Run On-Demand

```bash
modal run modal_app/app.py
```

## Running Tests

```bash
cd toyota-analytics
pip install -r requirements.txt
pytest -v
```

## Project Structure

```
toyota-analytics/
  config.py                          # Environment-based configuration
  main.py                            # CLI entry point
  conftest.py                        # Pytest path setup
  pytest.ini                         # Pytest configuration
  requirements.txt                   # Python dependencies
  .env.example                       # Environment variable template
  analytics/
    data_models.py                   # Pydantic event schemas
    tinybird_client.py               # Tinybird API client (ingest + query)
    pipeline.py                      # Async event consumer pipeline
  scraper/
    toyota_scraper.py                # AsyncIO web crawler
    page_analyzer.py                 # Sitemap/robots/content analysis
  modal_app/
    app.py                           # Modal serverless deployment
  tinybird/
    datasources/                     # Tinybird datasource definitions
      page_views.datasource
      navigation_events.datasource
      page_performance.datasource
      vehicle_listings.datasource
      user_journeys.datasource
      content_changes.datasource
      sitemap_updates.datasource
    pipes/                           # Tinybird analytics pipe definitions
      top_pages.pipe
      real_time_stats.pipe
      user_flow_analysis.pipe
      vehicle_popularity.pipe
      performance_overview.pipe
      content_change_feed.pipe
      navigation_map.pipe
  tests/
    test_data_models.py
    test_scraper.py
    test_tinybird_client.py
    test_pipeline.py
    test_page_analyzer.py
```
