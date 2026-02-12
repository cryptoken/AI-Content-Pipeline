import os
from datetime import datetime, timedelta
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import yaml
from pathlib import Path
from rich.console import Console

console = Console()

def load_config():
    config_path = Path(__file__).parent.parent / "config" / "sources.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)

def get_youtube_client():
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        raise ValueError("YOUTUBE_API_KEY not set in environment")
    return build("youtube", "v3", developerKey=api_key)

def scan_channel(youtube, channel_id: str, channel_name: str, 
                 days_back: int, min_views: int) -> list:
    """Fetch recent videos from a specific channel."""
    console.print(f"  Scanning [cyan]{channel_name}[/cyan]...")
    
    items = []
    published_after = (datetime.now() - timedelta(days=days_back)).isoformat() + "Z"
    
    try:
        # Get channel's upload playlist
        channel_resp = youtube.channels().list(
            part="contentDetails", id=channel_id
        ).execute()
        
        if not channel_resp.get("items"):
            console.print(f"    [yellow]Channel not found[/yellow]")
            return []
        
        uploads_id = channel_resp["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        
        # Get recent uploads
        playlist_resp = youtube.playlistItems().list(
            part="snippet", playlistId=uploads_id, maxResults=20
        ).execute()
        
        video_ids = [item["snippet"]["resourceId"]["videoId"] 
                     for item in playlist_resp.get("items", [])]
        
        if not video_ids:
            return []
        
        # Get video statistics
        videos_resp = youtube.videos().list(
            part="snippet,statistics", id=",".join(video_ids)
        ).execute()
        
        for video in videos_resp.get("items", []):
            views = int(video["statistics"].get("viewCount", 0))
            published = video["snippet"]["publishedAt"]
            
            # Filter by date and views
            if views >= min_views:
                items.append({
                    "source": "youtube",
                    "source_id": video["id"],
                    "title": video["snippet"]["title"],
                    "description": video["snippet"].get("description", "")[:500],
                    "url": f"https://youtube.com/watch?v={video['id']}",
                    "channel": channel_name,
                    "views": views,
                    "likes": int(video["statistics"].get("likeCount", 0)),
                    "comments": int(video["statistics"].get("commentCount", 0)),
                    "published_at": published,
                })
        
        console.print(f"    Found [green]{len(items)}[/green] videos with {min_views}+ views")
        
    except HttpError as e:
        console.print(f"    [red]Error: {e}[/red]")
    
    return items

def search_videos(youtube, query: str, days_back: int, min_views: int) -> list:
    """Search YouTube for videos matching a query."""
    console.print(f"  Searching for [cyan]{query}[/cyan]...")
    
    items = []
    published_after = (datetime.now() - timedelta(days=days_back)).isoformat() + "Z"
    
    try:
        search_resp = youtube.search().list(
            part="snippet", q=query, type="video",
            publishedAfter=published_after, maxResults=15,
            order="viewCount"
        ).execute()
        
        video_ids = [item["id"]["videoId"] for item in search_resp.get("items", [])]
        
        if not video_ids:
            return []
        
        videos_resp = youtube.videos().list(
            part="snippet,statistics", id=",".join(video_ids)
        ).execute()
        
        for video in videos_resp.get("items", []):
            views = int(video["statistics"].get("viewCount", 0))
            if views >= min_views:
                items.append({
                    "source": "youtube",
                    "source_id": video["id"],
                    "title": video["snippet"]["title"],
                    "description": video["snippet"].get("description", "")[:500],
                    "url": f"https://youtube.com/watch?v={video['id']}",
                    "channel": video["snippet"]["channelTitle"],
                    "views": views,
                    "likes": int(video["statistics"].get("likeCount", 0)),
                    "comments": int(video["statistics"].get("commentCount", 0)),
                    "published_at": video["snippet"]["publishedAt"],
                })
        
        console.print(f"    Found [green]{len(items)}[/green] results")
        
    except HttpError as e:
        console.print(f"    [red]Error: {e}[/red]")
    
    return items

def scan_youtube() -> list:
    """Main entry point - scan all configured YouTube sources."""
    config = load_config()["youtube"]
    youtube = get_youtube_client()
    
    all_items = []
    seen_ids = set()
    
    console.print("\n[bold]Scanning YouTube channels...[/bold]")
    for channel in config["channels"]:
        items = scan_channel(
            youtube, channel["channel_id"], channel["name"],
            config["days_back"], config["min_views"]
        )
        for item in items:
            if item["source_id"] not in seen_ids:
                item["channel_weight"] = channel.get("weight", 1.0)
                all_items.append(item)
                seen_ids.add(item["source_id"])
    
    console.print("\n[bold]Searching YouTube...[/bold]")
    for query in config["search_queries"]:
        items = search_videos(youtube, query, config["days_back"], config["min_views"])
        for item in items:
            if item["source_id"] not in seen_ids:
                item["channel_weight"] = 1.0
                all_items.append(item)
                seen_ids.add(item["source_id"])
    
    console.print(f"\n[bold green]Total YouTube items: {len(all_items)}[/bold green]")
    return all_items