# Product Requirements Document — AI Video Pipeline

## Overview

**Product**: AI Video Pipeline
**Purpose**: Automate the research and pre-production workflow for short-form AI/tech video content (60-90 seconds).
**Problem**: Manually tracking trending AI topics across YouTube, GitHub, and blogs is time-consuming and inconsistent. Content creators miss timely topics or cover saturated ones.
**Solution**: A pipeline that continuously scans multiple sources, scores topics using a weighted algorithm, and generates draft scripts and technical specs — reducing research time from hours to minutes.

---

## Target User

Solo AI/tech content creators who produce short-form videos (YouTube Shorts, TikTok, Reels) about AI tools, tutorials, and trends. The user needs to:
- Stay on top of rapidly evolving AI landscape
- Find topics that are timely, demoable, and accessible
- Avoid covering saturated or irrelevant topics
- Generate initial script drafts quickly

---

## Functional Requirements

### FR-1: Multi-Source Topic Discovery

The system scans three source types for AI-related topics:

#### FR-1.1: YouTube Scanner
- Monitor configured channels by channel ID
- Execute trending search queries
- Filter by minimum view count (configurable, default 10,000)
- Lookback window configurable (default 14 days)
- Extract: title, description, view count, likes, comments, publish date, channel info

#### FR-1.2: GitHub Scanner
- Search repositories by topic tags (e.g., `llm`, `ai-agents`, `mcp`, `rag`)
- Fetch trending repositories with AI keyword filtering
- Filter by minimum stars (configurable, default 100)
- Support multiple languages (Python, TypeScript, C#)
- Extract: name, description, stars, forks, language, topics, creation/push dates

#### FR-1.3: Web Scanner
- Scrape configured blog URLs using Firecrawl API
- Extract topics from page content using LLM analysis
- Parse structured topic data from markdown content
- Sources include: Anthropic, OpenAI, Hugging Face, Microsoft AI blogs

### FR-2: Intelligent Deduplication

- Normalize topic names to URL-safe slugs for comparison
- Track source-level items (video IDs, repo names) to avoid re-processing
- Cross-reference against covered videos database
- Aggregate information when same topic appears from multiple sources

### FR-3: Multi-Dimensional Scoring

Score each topic across 5 weighted components:

| Component | Weight | Calculation |
|-----------|--------|------------|
| **Recency** | 20% | Time decay curve: 1 day = 1.0, 3 days = 0.9, 7 days = 0.7, 14 days = 0.5, 14+ days = 0.3 |
| **Engagement** | 25% | Threshold-based: YouTube views or GitHub stars mapped to 0.4-1.0 scale |
| **Demoability** | 25% | Keyword matching in title/description against 3-tier keyword list (high/medium/low) |
| **Novelty** | 20% | Penalizes known/saturated concepts (ChatGPT, GPT-4, etc.); bonuses for repos < 30 days old |
| **Accessibility** | 10% | LLM assessment of how understandable the topic is for general tech audiences |

Additional scoring rules:
- **Blocklist**: Topics matching blocked terms (crypto, NFT, trading bot, etc.) are excluded entirely
- **Channel weight**: YouTube topics inherit a configurable weight multiplier from their source channel (0.5-2.0)
- **Final score**: Weighted sum of all components, multiplied by channel weight

### FR-4: Topic Status Management

Topics progress through a lifecycle:

```
new → considering → covered
                  → rejected
```

- `new`: Just discovered, not yet reviewed
- `considering`: Flagged for potential coverage
- `covered`: Video published (with optional video URL)
- `rejected`: Explicitly passed on

### FR-5: Content Generation

On demand, generate three outputs per topic using local LLM:

#### FR-5.1: Video Script
- 60-90 second voiceover format
- Includes timing markers per section
- Uses `[CUT TO:]` transition markers
- Structured as hook → explanation → demo walkthrough → call to action

#### FR-5.2: Diagram Specification
- Architecture/flow diagram in Draw.io format description
- Specifies boxes, connections, colors, and labels
- Visual representation of the topic's technical concepts

#### FR-5.3: Environment Specification
- Docker Compose configuration for hands-on demo
- Step-by-step setup instructions
- Commands to run the demo

### FR-6: Dual Interface

#### FR-6.1: CLI (Click)
- All operations available as CLI commands
- Rich terminal formatting with colored tables
- Suitable for automation and scripting (cron, task scheduler)

#### FR-6.2: Web Dashboard (Streamlit)
- 5-page navigation: Dashboard, Browse, Generate, Scan, Export
- Real-time stats with source breakdown
- Filterable topic table with score details
- One-click content generation
- CSV/JSON export

---

## Non-Functional Requirements

### NFR-1: Cost Efficiency
- All LLM operations use local Ollama — zero API costs for inference
- YouTube API has a free tier quota (10,000 units/day)
- GitHub API allows 60 unauthenticated requests/hour
- Firecrawl is optional and has a free tier

### NFR-2: Portability
- SQLite database — no external database server required
- Single `pip install -r requirements.txt` setup
- Cross-platform (Windows, macOS, Linux)

### NFR-3: Configurability
- Source list managed via YAML (no code changes to add channels/topics)
- Scoring weights and thresholds managed via YAML
- Blocklist and keyword lists managed via YAML
- LLM model configurable via environment variable

### NFR-4: Data Persistence
- All topics stored in SQLite with full score breakdowns
- Source items tracked for deduplication history
- Generated content stored both in database and as files
- Covered videos tracked to prevent re-discovery

---

## Data Model

### Topics Table
| Field | Type | Purpose |
|-------|------|---------|
| id | INTEGER PK | Auto-increment identifier |
| name | TEXT | Display name |
| slug | TEXT UNIQUE | Normalized name for deduplication |
| description | TEXT | Topic description from source |
| source | TEXT | Origin: youtube, github, web |
| source_url | TEXT | Link to original content |
| score_total | REAL | Weighted composite score |
| score_recency | REAL | Recency component (0-1) |
| score_engagement | REAL | Engagement component (0-1) |
| score_demoability | REAL | Demoability component (0-1) |
| score_novelty | REAL | Novelty component (0-1) |
| score_accessibility | REAL | Accessibility component (0-1) |
| views / stars / forks | INTEGER | Raw engagement metrics |
| status | TEXT | Lifecycle state |
| script_draft | TEXT | Generated script content |
| diagram_spec | TEXT | Generated diagram spec |
| environment_spec | TEXT | Generated environment spec |

### Covered Videos Table
Tracks published videos to prevent rediscovery of already-covered topics.

### Source Items Table
Raw items from each scan, keyed by (source, source_id) for deduplication.

---

## Configuration Specification

### sources.yaml

```yaml
youtube:
  channels:          # List of {channel_id, name, weight}
  search_queries:    # List of search strings
  min_views: 10000   # Minimum view threshold
  days_back: 14      # Lookback window in days

github:
  topics:            # List of topic tags to search
  languages:         # List of programming languages
  min_stars: 100     # Minimum star threshold
  time_range: weekly # Trending time range

web:
  sources:           # List of {name, url} for blog scraping
```

### scoring.yaml

```yaml
weights:              # Component weights (must sum to 1.0)
demoability_boost:    # Keyword tiers: high, medium, low
known_concepts:       # Saturated topics to penalize
blocklist:            # Terms that auto-reject a topic
engagement:           # Threshold tiers per source type
```

---

## Data Flow

```
1. SCAN
   ├── YouTube API → channel videos + search results
   ├── GitHub API  → topic repos + trending repos
   └── Firecrawl   → blog content → LLM extraction

2. DEDUPLICATE
   ├── Slugify topic name
   ├── Check against covered_videos table
   └── Check against source_items table

3. SCORE
   ├── Calculate 5 component scores
   ├── Apply channel weight multiplier
   ├── Check blocklist (reject if matched)
   └── Compute weighted total

4. STORE
   └── Insert/update topics table with scores and metadata

5. GENERATE (on demand)
   ├── Fetch topic from database
   ├── LLM → script draft
   ├── LLM → diagram specification
   ├── LLM → environment specification
   └── Save to database + output/ directory

6. TRACK
   └── Mark topic as covered with optional video URL
```

---

## Future Considerations

These are not current requirements but potential directions:

- **Scheduled scanning** — Cron/Task Scheduler automation for daily scans
- **Notification system** — Alert when high-scoring topics are discovered
- **Analytics** — Track which scored topics led to successful videos
- **Multi-model support** — Compare outputs from different LLMs
- **RSS/Atom feeds** — Additional source type beyond API scraping
- **API server** — REST API for integration with other tools
- **Topic clustering** — Group related topics to identify broader trends
