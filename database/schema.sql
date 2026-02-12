-- Topics discovered from research
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    slug TEXT UNIQUE NOT NULL,  -- normalized name for deduplication
    description TEXT,
    source TEXT NOT NULL,  -- 'youtube', 'github', 'manual'
    source_url TEXT,
    discovered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    -- Scoring components
    score_total REAL DEFAULT 0,
    score_recency REAL DEFAULT 0,
    score_engagement REAL DEFAULT 0,
    score_demoability REAL DEFAULT 0,
    score_novelty REAL DEFAULT 0,
    score_accessibility REAL DEFAULT 0,
    
    -- Engagement metrics
    views INTEGER DEFAULT 0,
    stars INTEGER DEFAULT 0,
    forks INTEGER DEFAULT 0,
    
    -- Status
    status TEXT DEFAULT 'new',  -- 'new', 'considering', 'covered', 'rejected'
    covered_at DATETIME,
    video_url TEXT,  -- Link to your video once published
    
    -- Content generation
    script_draft TEXT,
    diagram_spec TEXT,
    environment_spec TEXT,
    notes TEXT
);

-- Your covered videos (seeded manually + updated when you publish)
CREATE TABLE IF NOT EXISTS covered_videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    topic_slug TEXT NOT NULL,
    published_at DATETIME,
    video_url TEXT,
    notes TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Raw items from sources (for deduplication and history)
CREATE TABLE IF NOT EXISTS source_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,  -- 'youtube', 'github'
    source_id TEXT NOT NULL,  -- video ID or repo full name
    title TEXT NOT NULL,
    url TEXT,
    metrics_json TEXT,  -- Store raw metrics as JSON
    fetched_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, source_id)
);

-- Index for fast lookups
CREATE INDEX IF NOT EXISTS idx_topics_slug ON topics(slug);
CREATE INDEX IF NOT EXISTS idx_topics_status ON topics(status);
CREATE INDEX IF NOT EXISTS idx_topics_score ON topics(score_total DESC);
CREATE INDEX IF NOT EXISTS idx_covered_slug ON covered_videos(topic_slug);