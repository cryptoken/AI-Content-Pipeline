from dotenv import load_dotenv
load_dotenv()

import os
import yaml
import ollama
from pathlib import Path
from datetime import datetime
from rich.console import Console

console = Console()

def load_config():
    config_path = Path(__file__).parent.parent / "config" / "scoring.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)

def calculate_recency_score(item: dict) -> float:
    """Score based on how recent the item is. Newer = higher."""
    date_field = item.get("published_at") or item.get("pushed_at") or item.get("created_at")
    if not date_field:
        return 0.5
    
    try:
        if isinstance(date_field, str):
            pub_date = datetime.fromisoformat(date_field.replace("Z", "+00:00"))
        else:
            pub_date = date_field
        
        days_old = (datetime.now(pub_date.tzinfo) - pub_date).days
        
        if days_old <= 1:
            return 1.0
        elif days_old <= 3:
            return 0.9
        elif days_old <= 7:
            return 0.7
        elif days_old <= 14:
            return 0.5
        else:
            return 0.3
    except:
        return 0.5

def calculate_engagement_score(item: dict, config: dict) -> float:
    """Score based on views/stars/engagement."""
    thresholds = config["engagement"]
    
    if item["source"] == "youtube":
        views = item.get("views", 0)
        t = thresholds["youtube"]
        if views >= t["exceptional"]:
            return 1.0
        elif views >= t["high"]:
            return 0.8
        elif views >= t["medium"]:
            return 0.6
        else:
            return 0.4
    
    elif item["source"] == "github":
        stars = item.get("stars", 0)
        t = thresholds["github"]
        if stars >= t["exceptional"]:
            return 1.0
        elif stars >= t["high"]:
            return 0.8
        elif stars >= t["medium"]:
            return 0.6
        else:
            return 0.4
    
    return 0.5

def calculate_demoability_score(item: dict, config: dict) -> float:
    """Score based on whether this can be demoed in 60-90 seconds."""
    title = item.get("title", "").lower()
    desc = item.get("description", "").lower()
    text = f"{title} {desc}"
    
    boost = config["demoability_boost"]
    
    # Check for high-demoability keywords
    for kw in boost["high"]:
        if kw in text:
            return 0.9
    
    for kw in boost["medium"]:
        if kw in text:
            return 0.7
    
    for kw in boost["low"]:
        if kw in text:
            return 0.4
    
    return 0.5

def calculate_novelty_score(item: dict, config: dict) -> float:
    """Score based on whether this is a new concept vs. known stuff."""
    title = item.get("title", "").lower()
    desc = item.get("description", "").lower()
    text = f"{title} {desc}"
    
    # Check if it's a known/saturated concept
    for known in config["known_concepts"]:
        if known.lower() in text:
            return 0.3
    
    # New repos (by creation date) get novelty bonus
    if item["source"] == "github":
        created = item.get("created_at")
        if created:
            try:
                created_date = datetime.fromisoformat(created.replace("Z", "+00:00"))
                days_since_created = (datetime.now(created_date.tzinfo) - created_date).days
                if days_since_created <= 30:
                    return 0.9  # Brand new project
            except:
                pass
    
    return 0.6  # Default: moderately novel

def check_blocklist(item: dict, config: dict) -> bool:
    """Return True if item should be blocked."""
    title = item.get("title", "").lower()
    desc = item.get("description", "").lower()
    text = f"{title} {desc}"
    
    for blocked in config["blocklist"]:
        if blocked.lower() in text:
            return True
    return False

def llm_assess_accessibility(item: dict) -> float:
    """Use local LLM to assess if beginners can understand the hook."""
    try:
        model = "qwen2.5:7b"
        prompt = f"""Rate how accessible this AI topic is for a general tech audience (not AI experts) on a scale of 1-10.

Title: {item.get('title', '')}
Description: {item.get('description', '')[:300]}

Consider:
- Can someone understand the VALUE without deep AI knowledge?
- Is the use case relatable?
- Can it be explained in 15 seconds?

Reply with ONLY a number 1-10, nothing else."""

        response = ollama.chat(model=model, messages=[{"role": "user", "content": prompt}])
        score_text = response["message"]["content"].strip()
        score = int(score_text.split()[0])
        return min(max(score / 10.0, 0.1), 1.0)
    except Exception as e:
        console.print(f"    [yellow]LLM scoring failed: {e}[/yellow]")
        return 0.5

def score_item(item: dict, use_llm: bool = True) -> dict:
    """Calculate all scores for an item."""
    config = load_config()
    
    # Check blocklist first
    if check_blocklist(item, config):
        return {"total": 0, "blocked": True}
    
    weights = config["weights"]
    
    scores = {
        "recency": calculate_recency_score(item),
        "engagement": calculate_engagement_score(item, config),
        "demoability": calculate_demoability_score(item, config),
        "novelty": calculate_novelty_score(item, config),
        "accessibility": llm_assess_accessibility(item) if use_llm else 0.5,
    }
    
    # Apply channel weight boost for YouTube
    channel_weight = item.get("channel_weight", 1.0)
    
    # Calculate weighted total
    total = sum(scores[k] * weights[k] for k in weights.keys())
    total *= channel_weight
    
    scores["total"] = round(total, 3)
    return scores

def extract_topic_name(item: dict) -> str:
    """Extract a clean topic name from the item."""
    title = item.get("title", "")
    
    # For YouTube, try to extract the key concept
    # Remove common prefixes/suffixes
    for remove in ["how to", "tutorial", "guide", "explained", "in 2024", "in 2025", 
                   "full course", "crash course", "!", "?", "|"]:
        title = title.lower().replace(remove.lower(), "")
    
    return title.strip().title()[:100]