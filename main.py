#!/usr/bin/env python3
import click
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

load_dotenv()

console = Console()

@click.group()
def cli():
    """AI Video Pipeline - Research, score, and generate content for AI videos."""
    pass

@cli.command()
def init_db():
    """Initialize the SQLite database."""
    from database.db import init_db as do_init, add_covered_video
    do_init()
    console.print("\n[bold]Seeding database with your existing videos...[/bold]")
    add_covered_video("Local RAG Tutorial", "local-rag")
    add_covered_video("MCP Explained", "mcp")
    console.print("[green]Added 2 covered videos: Local RAG, MCP[/green]")

@cli.command()
@click.option("--skip-llm", is_flag=True, help="Skip LLM-based scoring (faster)")
@click.option("--skip-web", is_flag=True, help="Skip Firecrawl web sources")
def scan(skip_llm, skip_web):
    """Scan all sources for new topics."""
    from research.youtube_scanner import scan_youtube
    from research.github_scanner import scan_github
    from research.scorer import score_item, extract_topic_name
    from database.db import add_topic, record_source_item, is_covered, slugify
    
    console.print(Panel.fit("[bold blue]AI Video Pipeline - Scanning Sources[/bold blue]"))
    
    youtube_items = scan_youtube()
    github_items = scan_github()
    
    web_items = []
    if not skip_web:
        try:
            from research.web_scanner import scan_web
            web_items = scan_web()
        except ImportError:
            console.print("[yellow]Web scanner not available[/yellow]")
        except Exception as e:
            console.print(f"[yellow]Web scanning failed: {e}[/yellow]")
    
    all_items = youtube_items + github_items + web_items
    console.print(f"\n[bold]Total items found: {len(all_items)}[/bold]")
    
    console.print("\n[bold]Scoring items...[/bold]")
    new_topics = 0
    
    for item in all_items:
        record_source_item(
            item["source"], item["source_id"], item["title"],
            item.get("url", ""), 
            {"views": item.get("views"), "stars": item.get("stars")}
        )
        
        topic_name = extract_topic_name(item)
        if is_covered(slugify(topic_name)):
            continue
        
        scores = score_item(item, use_llm=not skip_llm)
        if scores.get("blocked"):
            continue
        
        metrics = {
            "views": item.get("views", 0),
            "stars": item.get("stars", 0),
            "forks": item.get("forks", 0),
        }
        
        topic_id = add_topic(
            topic_name, item.get("description", ""),
            item["source"], item.get("url", ""),
            scores, metrics
        )
        
        if topic_id:
            new_topics += 1
            console.print(f"  + {topic_name} (score: {scores['total']:.2f})")
    
    console.print(f"\n[bold green]Added {new_topics} new topics[/bold green]")

@cli.command()
@click.option("--limit", "-n", default=10, help="Number of topics to show")
@click.option("--all", "show_all", is_flag=True, help="Include covered topics")
def topics(limit, show_all):
    """View ranked topics."""
    from database.db import get_ranked_topics
    
    topics = get_ranked_topics(limit=limit, include_covered=show_all)
    
    if not topics:
        console.print("[yellow]No topics found. Run 'scan' first.[/yellow]")
        return
    
    table = Table(title="Ranked Topics")
    table.add_column("#", style="dim", width=3)
    table.add_column("Topic", style="cyan", max_width=40)
    table.add_column("Score", justify="right")
    table.add_column("Source", width=8)
    table.add_column("Engagement", justify="right")
    table.add_column("Status", width=10)
    
    for i, topic in enumerate(topics, 1):
        engagement = topic.get("views") or topic.get("stars") or 0
        eng_str = f"{engagement:,}" if engagement else "-"
        status_color = {"new": "green", "considering": "yellow", "covered": "dim"}.get(topic["status"], "white")
        table.add_row(
            str(i),
            topic["name"][:40],
            f"{topic['score_total']:.2f}",
            topic["source"],
            eng_str,
            f"[{status_color}]{topic['status']}[/{status_color}]"
        )
    
    console.print(table)

@cli.command()
@click.argument("topic_name")
@click.option("--video-url", help="URL of your published video")
def covered(topic_name, video_url):
    """Mark a topic as covered."""
    from database.db import mark_covered, slugify
    slug = slugify(topic_name)
    mark_covered(slug, video_url)
    console.print(f"[green]Marked '{topic_name}' as covered[/green]")

@cli.command()
@click.argument("topic_name")
@click.option("--output", "-o", type=click.Path(), help="Output directory")
def generate(topic_name, output):
    """Generate script, diagram spec, and environment for a topic."""
    from database.db import get_topic_by_slug, slugify, update_topic_content
    from content.script_generator import generate_all_content
    
    slug = slugify(topic_name)
    topic = get_topic_by_slug(slug)
    
    if not topic:
        console.print(f"[yellow]Topic '{topic_name}' not found in database.[/yellow]")
        console.print("Creating content from name only...")
        topic = {"name": topic_name, "description": "", "source_url": ""}
    
    content = generate_all_content(topic)
    
    update_topic_content(slug, content["script"], content["diagram_spec"], content["environment_spec"])
    
    output_dir = Path(output) if output else Path("output") / slug
    output_dir.mkdir(parents=True, exist_ok=True)
    
    (output_dir / "script.md").write_text(content["script"], encoding="utf-8")
    (output_dir / "diagram_spec.md").write_text(content["diagram_spec"], encoding="utf-8")
    (output_dir / "environment_spec.md").write_text(content["environment_spec"], encoding="utf-8")
    
    console.print(f"\n[bold green]Content generated![/bold green]")
    console.print(f"Output saved to: {output_dir}")
    console.print("\nFiles created:")
    console.print("  - script.md (voiceover script)")
    console.print("  - diagram_spec.md (Draw.io diagram specification)")
    console.print("  - environment_spec.md (Docker Compose + setup instructions)")

@cli.command()
@click.argument("topic_name")
def show(topic_name):
    """Show details for a specific topic."""
    from database.db import get_topic_by_slug, slugify
    
    topic = get_topic_by_slug(slugify(topic_name))
    
    if not topic:
        console.print(f"[red]Topic '{topic_name}' not found[/red]")
        return
    
    console.print(Panel(f"[bold]{topic['name']}[/bold]", subtitle=topic['source']))
    console.print(f"\n[bold]Description:[/bold] {topic['description'][:300]}...")
    console.print(f"\n[bold]URL:[/bold] {topic['source_url']}")
    console.print(f"\n[bold]Scores:[/bold]")
    console.print(f"  Total: {topic['score_total']:.2f}")
    console.print(f"  Recency: {topic['score_recency']:.2f}")
    console.print(f"  Engagement: {topic['score_engagement']:.2f}")
    console.print(f"  Demoability: {topic['score_demoability']:.2f}")
    console.print(f"  Novelty: {topic['score_novelty']:.2f}")
    console.print(f"  Accessibility: {topic['score_accessibility']:.2f}")
    
    if topic.get("script_draft"):
        console.print("\n[bold green]✓ Script generated[/bold green]")
    if topic.get("diagram_spec"):
        console.print("[bold green]✓ Diagram spec generated[/bold green]")
    if topic.get("environment_spec"):
        console.print("[bold green]✓ Environment spec generated[/bold green]")

if __name__ == "__main__":
    cli()