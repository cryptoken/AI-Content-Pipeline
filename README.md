# AI Video Pipeline

An automated research and pre-production system that discovers, scores, and generates content for short-form AI/tech videos (60-90 seconds).

It scans YouTube, GitHub, and tech blogs to find trending AI topics, ranks them using a multi-dimensional scoring algorithm, and generates video scripts, diagram specs, and environment setups — all powered by a local LLM.

## How It Works

```
YouTube Channels ─┐
Trending Searches ─┤
GitHub Trending   ─┼──▶ Deduplicate ──▶ Score ──▶ Rank ──▶ Generate
GitHub Topics     ─┤        │              │                    │
Tech Blogs (Web)  ─┘        │              │                    │
                        Slug-based     5-component          Script +
                        matching       weighted algo        Diagram +
                                                           Environment
```

**Scan** topics from 3 source types → **Score** with 5 weighted dimensions → **Store** in SQLite → **Generate** production-ready content on demand.

## Features

- **Multi-source discovery** — YouTube channels, GitHub repos, and web blogs scanned automatically
- **Intelligent deduplication** — Slug normalization prevents duplicate topics across sources
- **5-component scoring** — Recency, engagement, demoability, novelty, accessibility
- **Local LLM generation** — Uses Ollama (no API costs) for scoring and content generation
- **Dual interface** — CLI for automation, Streamlit dashboard for visual browsing
- **Configurable** — YAML files control sources, scoring weights, and blocklists
- **Export** — CSV and JSON export from the dashboard

## Quick Start

### Prerequisites

- Python 3.9+
- [Ollama](https://ollama.com) installed and running
- YouTube Data API v3 key ([get one here](https://console.cloud.google.com/apis/credentials))

### Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/AI-Video-Pipeline.git
cd AI-Video-Pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Pull the LLM model
ollama pull qwen2.5:7b

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Initialize database
python main.py init-db
```

### Usage

```bash
# Scan all sources for topics
python main.py scan

# Scan without LLM scoring (faster) or web sources
python main.py scan --skip-llm --skip-web

# View top-ranked topics
python main.py topics

# Show details for a topic
python main.py show "topic name"

# Generate script, diagram, and environment spec
python main.py generate "topic name"

# Mark a topic as covered after publishing
python main.py covered "topic name" --video-url https://youtube.com/watch?v=...
```

### Web Dashboard

```bash
streamlit run app.py
```

The dashboard provides:
- Stats overview with source breakdown
- Filterable topic browser with score details
- One-click content generation
- Scan triggering from the UI
- CSV/JSON export

## Scoring Algorithm

Each topic is scored across 5 dimensions with configurable weights:

| Component | Weight | What It Measures |
|-----------|--------|-----------------|
| Recency | 20% | How new the content is (1-14 day curve) |
| Engagement | 25% | Views (YouTube) or stars (GitHub) |
| Demoability | 25% | Keyword matching for tutorial-friendly content |
| Novelty | 20% | Avoids saturated topics, boosts new projects |
| Accessibility | 10% | LLM-assessed beginner friendliness |

Topics matching blocklist terms (crypto, NFT, etc.) are automatically filtered out. YouTube channels can have weight boosts configured in `sources.yaml`.

## Content Generation

For any ranked topic, the pipeline generates three outputs using the local LLM:

1. **Script** (`script.md`) — 60-90 second voiceover with timing markers and `[CUT TO:]` transitions
2. **Diagram Spec** (`diagram_spec.md`) — Draw.io format architecture diagram description
3. **Environment Spec** (`environment_spec.md`) — Docker Compose setup with demo walkthrough

Output is saved to `output/<topic-slug>/`.

## Project Structure

```
AI-Video-Pipeline/
├── main.py                 # CLI entry point (Click)
├── app.py                  # Streamlit web dashboard
├── research/
│   ├── youtube_scanner.py  # YouTube channel monitoring + trending
│   ├── github_scanner.py   # GitHub trending repos + topic search
│   ├── web_scanner.py      # Web scraping via Firecrawl
│   └── scorer.py           # Multi-dimensional scoring
├── content/
│   └── script_generator.py # LLM-based content generation
├── database/
│   ├── db.py               # SQLite operations
│   └── schema.sql          # Database schema
├── config/
│   ├── sources.yaml        # What to scan (channels, topics, URLs)
│   └── scoring.yaml        # Scoring weights and parameters
├── data/                   # SQLite database (gitignored)
└── output/                 # Generated content (gitignored)
```

## Configuration

### Sources (`config/sources.yaml`)

Control what gets scanned:
- YouTube channels with custom weight boosts
- Search queries for trending content
- GitHub topic tags and languages
- Web blog URLs for scraping

### Scoring (`config/scoring.yaml`)

Tune the scoring behavior:
- Weight distribution per component
- Demoability keyword tiers (high/medium/low)
- Known/saturated concept list
- Blocklist terms
- Engagement thresholds per source

## Tech Stack

| Component | Technology |
|-----------|-----------|
| CLI | Click + Rich |
| Web UI | Streamlit |
| Database | SQLite |
| LLM | Ollama (local) |
| YouTube API | google-api-python-client |
| GitHub API | requests |
| Web Scraping | Firecrawl (optional) |
| Config | YAML + python-dotenv |

## License

MIT License. See [LICENSE](LICENSE) for details.
