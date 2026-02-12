import os
import ollama
from rich.console import Console

console = Console()

SCRIPT_TEMPLATE = """You are writing a voiceover script for a 60-90 second short-form video about an AI/tech topic.

STYLE GUIDELINES:
- Deadpan delivery with occasional absurd humor (played completely straight)
- Technical but accessible - explain value to non-experts
- Structure: Hook (5-10s) → What it is (10-15s) → Demo walkthrough narration (40-60s) → Wrap (5-10s)
- Include [CUT TO: description] markers for when to show diagrams or screen captures
- Write exactly what to say out loud, not stage directions

TOPIC: {topic_name}

TOPIC DESCRIPTION: {topic_description}

SOURCE: {source_url}

Write the voiceover script. Include timing estimates in brackets like [0:00-0:10].
"""

DIAGRAM_TEMPLATE = """You are creating a specification for a technical diagram to be made in Draw.io.

TOPIC: {topic_name}
DESCRIPTION: {topic_description}

Create a specification for a diagram that explains this concept. Include:
1. Diagram type (flowchart, architecture, sequence, etc.)
2. All boxes/nodes with their labels
3. All connections/arrows with their labels
4. Any groupings or containers
5. Suggested colors (keep it simple: 2-3 colors max)

Be specific enough that someone could recreate this exactly in Draw.io.
"""

ENVIRONMENT_TEMPLATE = """You are creating a Docker Compose specification for a demo environment.

TOPIC: {topic_name}
DESCRIPTION: {topic_description}

Create a docker-compose.yml that sets up a working demo of this concept. Requirements:
- Should spin up and be usable within 60 seconds
- Include any necessary environment variables with sensible defaults
- Add comments explaining what each service does
- If it needs a UI, include one (Gradio, Streamlit, or simple web interface)
- Prefer lightweight images where possible

Also provide:
1. A README section explaining how to run it
2. Any additional files needed (configs, sample data)
3. What to demonstrate once it's running
"""

def generate_script(topic_name: str, topic_description: str, source_url: str) -> str:
    """Generate a voiceover script for a video."""
    console.print(f"[bold]Generating script for:[/bold] {topic_name}")
    
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    prompt = SCRIPT_TEMPLATE.format(
        topic_name=topic_name,
        topic_description=topic_description,
        source_url=source_url
    )
    
    try:
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response["message"]["content"]
    except Exception as e:
        console.print(f"[red]Error generating script: {e}[/red]")
        return ""

def generate_diagram_spec(topic_name: str, topic_description: str) -> str:
    """Generate a diagram specification for Draw.io."""
    console.print(f"[bold]Generating diagram spec for:[/bold] {topic_name}")
    
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    prompt = DIAGRAM_TEMPLATE.format(
        topic_name=topic_name,
        topic_description=topic_description
    )
    
    try:
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response["message"]["content"]
    except Exception as e:
        console.print(f"[red]Error generating diagram spec: {e}[/red]")
        return ""

def generate_environment_spec(topic_name: str, topic_description: str) -> str:
    """Generate a Docker Compose environment specification."""
    console.print(f"[bold]Generating environment spec for:[/bold] {topic_name}")
    
    model = os.getenv("OLLAMA_MODEL", "llama3.2")
    prompt = ENVIRONMENT_TEMPLATE.format(
        topic_name=topic_name,
        topic_description=topic_description
    )
    
    try:
        response = ollama.chat(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response["message"]["content"]
    except Exception as e:
        console.print(f"[red]Error generating environment spec: {e}[/red]")
        return ""

def generate_all_content(topic: dict) -> dict:
    """Generate all content for a topic."""
    name = topic.get("name", topic.get("title", "Unknown"))
    desc = topic.get("description", "")
    url = topic.get("source_url", topic.get("url", ""))
    
    return {
        "script": generate_script(name, desc, url),
        "diagram_spec": generate_diagram_spec(name, desc),
        "environment_spec": generate_environment_spec(name, desc),
    }