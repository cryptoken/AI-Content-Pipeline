import sqlite3
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Optional

DB_PATH = Path(__file__).parent.parent / "data" / "pipeline.db"

def get_connection():
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    schema_path = Path(__file__).parent / "schema.sql"
    conn = get_connection()
    with open(schema_path) as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")

def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    return text[:100]

def topic_exists(slug: str) -> bool:
    conn = get_connection()
    cur = conn.execute("SELECT 1 FROM topics WHERE slug = ?", (slug,))
    exists = cur.fetchone() is not None
    conn.close()
    return exists

def is_covered(slug: str) -> bool:
    conn = get_connection()
    cur = conn.execute(
        "SELECT 1 FROM topics WHERE slug = ? AND status = 'covered' "
        "UNION SELECT 1 FROM covered_videos WHERE topic_slug = ?",
        (slug, slug)
    )
    covered = cur.fetchone() is not None
    conn.close()
    return covered

def add_topic(name: str, description: str, source: str, source_url: str,
              scores: dict, metrics: dict) -> Optional[int]:
    slug = slugify(name)
    if topic_exists(slug):
        return None
    
    conn = get_connection()
    cur = conn.execute("""
        INSERT INTO topics (name, slug, description, source, source_url,
            score_total, score_recency, score_engagement, score_demoability,
            score_novelty, score_accessibility, views, stars, forks)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name, slug, description, source, source_url,
        scores.get('total', 0), scores.get('recency', 0),
        scores.get('engagement', 0), scores.get('demoability', 0),
        scores.get('novelty', 0), scores.get('accessibility', 0),
        metrics.get('views', 0), metrics.get('stars', 0), metrics.get('forks', 0)
    ))
    topic_id = cur.lastrowid
    conn.commit()
    conn.close()
    return topic_id

def get_ranked_topics(limit: int = 20, include_covered: bool = False):
    conn = get_connection()
    query = "SELECT * FROM topics WHERE status != 'rejected'"
    if not include_covered:
        query += " AND status != 'covered'"
    query += " ORDER BY score_total DESC LIMIT ?"
    
    cur = conn.execute(query, (limit,))
    topics = [dict(row) for row in cur.fetchall()]
    conn.close()
    return topics

def mark_covered(slug: str, video_url: str = None):
    conn = get_connection()
    conn.execute("""
        UPDATE topics SET status = 'covered', covered_at = ?, video_url = ?
        WHERE slug = ?
    """, (datetime.now().isoformat(), video_url, slug))
    conn.commit()
    conn.close()

def add_covered_video(title: str, topic_slug: str, video_url: str = None):
    conn = get_connection()
    conn.execute("""
        INSERT INTO covered_videos (title, topic_slug, video_url)
        VALUES (?, ?, ?)
    """, (title, slugify(topic_slug), video_url))
    conn.commit()
    conn.close()

def record_source_item(source: str, source_id: str, title: str, 
                       url: str, metrics: dict):
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO source_items (source, source_id, title, url, metrics_json, fetched_at) VALUES (?, ?, ?, ?, ?, ?)",
        (source, source_id, title, url, json.dumps(metrics), datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def update_topic_content(slug: str, script: str = None, 
                         diagram: str = None, environment: str = None):
    conn = get_connection()
    updates = []
    params = []
    if script:
        updates.append("script_draft = ?")
        params.append(script)
    if diagram:
        updates.append("diagram_spec = ?")
        params.append(diagram)
    if environment:
        updates.append("environment_spec = ?")
        params.append(environment)
    
    if updates:
        params.append(slug)
        conn.execute(f"UPDATE topics SET {', '.join(updates)} WHERE slug = ?", params)
        conn.commit()
    conn.close()

def get_topic_by_slug(slug: str) -> Optional[dict]:
    conn = get_connection()
    cur = conn.execute("SELECT * FROM topics WHERE slug = ?", (slug,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None