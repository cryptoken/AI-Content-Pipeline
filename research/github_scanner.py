import os
import requests
from datetime import datetime, timedelta
import yaml
from pathlib import Path
from rich.console import Console

console = Console()

GITHUB_API = "https://api.github.com"

def load_config():
    config_path = Path(__file__).parent.parent / "config" / "sources.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)

def get_headers():
    headers = {"Accept": "application/vnd.github.v3+json"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"token {token}"
    return headers

def search_repos_by_topic(topic, min_stars, days_back):
    console.print(f"  Searching topic: [cyan]{topic}[/cyan]...")
    since_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")
    query = f"topic:{topic} stars:>={min_stars} pushed:>={since_date}"
    items = []
    try:
        resp = requests.get(
            f"{GITHUB_API}/search/repositories",
            headers=get_headers(),
            params={"q": query, "sort": "stars", "order": "desc", "per_page": 20}
        )
        resp.raise_for_status()
        data = resp.json()
        for repo in data.get("items", []):
            items.append({
                "source": "github",
                "source_id": repo["full_name"],
                "title": repo["name"],
                "description": repo.get("description", "")[:500] if repo.get("description") else "",
                "url": repo["html_url"],
                "stars": repo["stargazers_count"],
                "forks": repo["forks_count"],
                "language": repo.get("language"),
                "topics": repo.get("topics", []),
                "pushed_at": repo["pushed_at"],
                "created_at": repo["created_at"],
            })
        console.print(f"    Found [green]{len(items)}[/green] repos")
    except requests.RequestException as e:
        console.print(f"    [red]Error: {e}[/red]")
    return items

def get_trending_repos(language=None, since="weekly"):
    lang_str = f" language:{language}" if language else ""
    console.print(f"  Fetching trending{lang_str}...")
    days = {"daily": 1, "weekly": 7, "monthly": 30}.get(since, 7)
    since_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
    query = f"created:>={since_date} stars:>=50{lang_str}"
    items = []
    try:
        resp = requests.get(
            f"{GITHUB_API}/search/repositories",
            headers=get_headers(),
            params={"q": query, "sort": "stars", "order": "desc", "per_page": 30}
        )
        resp.raise_for_status()
        data = resp.json()
        ai_keywords = ["ai", "llm", "gpt", "ml", "machine-learning", "neural", "agent", "rag", "vector", "embedding", "transformer", "ollama"]
        for repo in data.get("items", []):
            name_lower = repo["name"].lower()
            desc_lower = (repo.get("description") or "").lower()
            topics = repo.get("topics", [])
            is_ai_related = (
                any(kw in name_lower for kw in ai_keywords) or
                any(kw in desc_lower for kw in ai_keywords) or
                any(kw in t for t in topics for kw in ai_keywords)
            )
            if is_ai_related:
                items.append({
                    "source": "github",
                    "source_id": repo["full_name"],
                    "title": repo["name"],
                    "description": repo.get("description", "")[:500] if repo.get("description") else "",
                    "url": repo["html_url"],
                    "stars": repo["stargazers_count"],
                    "forks": repo["forks_count"],
                    "language": repo.get("language"),
                    "topics": topics,
                    "pushed_at": repo["pushed_at"],
                    "created_at": repo["created_at"],
                })
        console.print(f"    Found [green]{len(items)}[/green] AI-related trending repos")
    except requests.RequestException as e:
        console.print(f"    [red]Error: {e}[/red]")
    return items

def scan_github():
    config = load_config()["github"]
    all_items = []
    seen_ids = set()
    console.print("\n[bold]Scanning GitHub topics...[/bold]")
    days = {"daily": 1, "weekly": 7, "monthly": 30}.get(config["time_range"], 7)
    for topic in config["topics"]:
        items = search_repos_by_topic(topic, config["min_stars"], days)
        for item in items:
            if item["source_id"] not in seen_ids:
                all_items.append(item)
                seen_ids.add(item["source_id"])
    console.print("\n[bold]Scanning GitHub trending...[/bold]")
    for lang in config.get("languages", [None]):
        items = get_trending_repos(lang, config["time_range"])
        for item in items:
            if item["source_id"] not in seen_ids:
                all_items.append(item)
                seen_ids.add(item["source_id"])
    console.print(f"\n[bold green]Total GitHub items: {len(all_items)}[/bold green]")
    return all_items