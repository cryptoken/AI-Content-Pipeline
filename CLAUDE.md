# AI Video Pipeline

Automated research and pre-production system for short-form AI/tech videos.

## Quick Reference

- **CLI**: `python main.py <command>` (Click framework)
- **Dashboard**: `streamlit run app.py`
- **Database**: SQLite at `data/pipeline.db`
- **LLM**: Ollama (local) — model configured in `.env`
- **Config**: `config/sources.yaml` and `config/scoring.yaml`

## Commands

```bash
python main.py init-db                              # Setup database
python main.py scan [--skip-llm] [--skip-web]       # Scan sources
python main.py topics [-n 10] [--all]               # List ranked topics
python main.py show "topic name"                    # Topic details
python main.py generate "topic name" [-o DIR]       # Generate content
python main.py covered "topic name" [--video-url]   # Mark as covered
```

## Architecture

```
main.py / app.py          Entry points (CLI / Streamlit)
research/                  Scanners + scoring
  youtube_scanner.py       YouTube API → items
  github_scanner.py        GitHub API → items
  web_scanner.py           Firecrawl → items
  scorer.py                5-component weighted scoring
content/
  script_generator.py      Ollama → script, diagram, environment
database/
  db.py                    SQLite CRUD, dedup, slugify
  schema.sql               3 tables: topics, covered_videos, source_items
config/
  sources.yaml             Channels, queries, topics, URLs to scan
  scoring.yaml             Weights, keywords, blocklist, thresholds
```

## Development Conventions

- **No hardcoded secrets** — all keys go in `.env` (gitignored)
- **Config over code** — scoring weights and sources live in YAML
- **Local LLM only** — Ollama for all AI features, no paid API calls
- **Deduplication** — `slugify()` normalizes topic names before insert
- **Status flow**: `new` → `considering` → `covered` / `rejected`

## Key Patterns

- Scanners return `list[dict]` with consistent keys: `title`, `description`, `source`, `source_id`, `url`, plus source-specific fields (`views`, `stars`, etc.)
- `scorer.py` loads config fresh each call — safe to edit `scoring.yaml` between runs
- `app.py` shells out to `main.py` for scan/generate — keeps logic in one place
- Database uses `Row` factory — all query results are dict-accessible

## Dependencies

Core: `click`, `rich`, `pyyaml`, `python-dotenv`, `ollama`, `requests`, `google-api-python-client`
Dashboard: `streamlit`, `pandas`
Optional: `firecrawl-py` (web scanning)

## See Also

- [PRD.md](PRD.md) — Full product requirements and specifications
- [README.md](README.md) — Setup guide and usage documentation
