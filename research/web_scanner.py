from dotenv import load_dotenv
load_dotenv()

import os
import yaml
from pathlib import Path
from rich.console import Console
from firecrawl import Firecrawl

console = Console()

def load_config():
    config_path = Path(__file__).parent.parent / "config" / "sources.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)

def get_firecrawl_client():
    api_key = os.getenv("FIRECRAWL_API_KEY")
    if not api_key:
        console.print("[yellow]FIRECRAWL_API_KEY not set - skipping web sources[/yellow]")
        return None
    return Firecrawl(api_key=api_key)

def scrape_url(client, url, name):
    console.print(f"  Scraping [cyan]{name}[/cyan]...")
    try:
        result = client.scrape(url, formats=["markdown"])
        # Handle Document object - try different access methods
        content = None
        if hasattr(result, 'markdown'):
            content = result.markdown
        elif hasattr(result, 'data') and hasattr(result.data, 'markdown'):
            content = result.data.markdown
        elif isinstance(result, dict):
            content = result.get("markdown") or result.get("data", {}).get("markdown")
        
        if content:
            console.print(f"    [green]Success - {len(content)} chars[/green]")
            return {
                "url": url,
                "name": name,
                "content": content[:10000],
                "success": True
            }
        else:
            console.print(f"    [yellow]No content returned[/yellow]")
    except Exception as e:
        console.print(f"    [red]Error: {e}[/red]")
    return {"url": url, "name": name, "content": "", "success": False}

def extract_topics_from_content(content, source_name, source_url):
    import ollama
    import json
    
    model = "qwen2.5:7b"
    prompt = f"""Analyze this content and extract AI/ML topics that would make good short-form video content.

Content from {source_name}:
{content[:5000]}

Return a JSON array of topics. Each topic should have:
- name: short topic name (2-5 words)
- description: one sentence description
- why_interesting: why this would make good video content

Return ONLY valid JSON array, no other text. Example:
[
  {{"name": "Local LLM Agents", "description": "New framework for running AI agents locally", "why_interesting": "Hands-on demo potential, trending topic"}}
]

If no relevant AI topics found, return empty array: []"""

    try:
        response = ollama.chat(model=model, messages=[{"role": "user", "content": prompt}])
        response_text = response["message"]["content"].strip()
        
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0]
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0]
        
        topics = json.loads(response_text)
        
        items = []
        for topic in topics:
            items.append({
                "source": "web",
                "source_id": f"{source_name}:{topic.get('name', 'unknown')}",
                "title": topic.get("name", "Unknown"),
                "description": f"{topic.get('description', '')} - {topic.get('why_interesting', '')}",
                "url": source_url,
                "views": 0,
                "stars": 0,
                "forks": 0,
            })
        
        console.print(f"    Extracted [green]{len(items)}[/green] topics")
        return items
        
    except Exception as e:
        console.print(f"    [yellow]LLM extraction failed: {e}[/yellow]")
        return []

def scan_web():
    config = load_config()
    web_config = config.get("web", {})
    
    if not web_config.get("sources"):
        console.print("[yellow]No web sources configured in sources.yaml[/yellow]")
        return []
    
    client = get_firecrawl_client()
    if not client:
        return []
    
    all_items = []
    seen_ids = set()
    
    console.print("\n[bold]Scanning web sources with Firecrawl...[/bold]")
    
    for source in web_config["sources"]:
        url = source.get("url")
        name = source.get("name", url)
        
        if not url:
            continue
        
        scraped = scrape_url(client, url, name)
        
        if scraped["success"] and scraped["content"]:
            topics = extract_topics_from_content(
                scraped["content"], 
                name, 
                url
            )
            
            for item in topics:
                if item["source_id"] not in seen_ids:
                    all_items.append(item)
                    seen_ids.add(item["source_id"])
    
    console.print(f"\n[bold green]Total web items: {len(all_items)}[/bold green]")
    return all_items