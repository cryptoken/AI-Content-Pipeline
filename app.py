import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
import subprocess
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv()

from database.db import (
    get_connection, get_ranked_topics, get_topic_by_slug, 
    mark_covered, slugify
)

st.set_page_config(
    page_title="AI Video Pipeline",
    page_icon="🎬",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
    }
    .topic-card {
        background: #f8f9fa;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
        border-left: 4px solid #667eea;
    }
    .score-high { color: #28a745; font-weight: bold; }
    .score-medium { color: #ffc107; font-weight: bold; }
    .score-low { color: #dc3545; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

def get_stats():
    conn = get_connection()
    stats = {
        "total": conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0],
        "new": conn.execute("SELECT COUNT(*) FROM topics WHERE status = 'new'").fetchone()[0],
        "covered": conn.execute("SELECT COUNT(*) FROM topics WHERE status = 'covered'").fetchone()[0],
        "youtube": conn.execute("SELECT COUNT(*) FROM topics WHERE source = 'youtube'").fetchone()[0],
        "github": conn.execute("SELECT COUNT(*) FROM topics WHERE source = 'github'").fetchone()[0],
        "web": conn.execute("SELECT COUNT(*) FROM topics WHERE source = 'web'").fetchone()[0],
    }
    conn.close()
    return stats

def get_all_topics(source_filter=None, status_filter=None, limit=100):
    conn = get_connection()
    query = "SELECT * FROM topics WHERE 1=1"
    params = []
    
    if source_filter and source_filter != "All":
        query += " AND source = ?"
        params.append(source_filter.lower())
    
    if status_filter and status_filter != "All":
        query += " AND status = ?"
        params.append(status_filter.lower())
    
    query += " ORDER BY score_total DESC LIMIT ?"
    params.append(limit)
    
    cur = conn.execute(query, params)
    topics = [dict(row) for row in cur.fetchall()]
    conn.close()
    return topics

def run_scan(skip_llm=False, skip_web=False):
    cmd = [sys.executable, "main.py", "scan"]
    if skip_llm:
        cmd.append("--skip-llm")
    if skip_web:
        cmd.append("--skip-web")
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout + result.stderr

def generate_content(topic_name):
    cmd = [sys.executable, "main.py", "generate", topic_name]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout + result.stderr

# Sidebar
st.sidebar.title("🎬 AI Video Pipeline")
page = st.sidebar.radio("Navigation", ["Dashboard", "Browse Topics", "Generate Content", "Run Scan", "Export"])

# Dashboard Page
if page == "Dashboard":
    st.title("📊 Dashboard")
    
    stats = get_stats()
    
    # Metrics row
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Topics", stats["total"])
    col2.metric("New Topics", stats["new"], delta=None)
    col3.metric("Covered", stats["covered"])
    col4.metric("Coverage Rate", f"{(stats['covered']/max(stats['total'],1)*100):.0f}%")
    
    st.divider()
    
    # Source breakdown
    col1, col2, col3 = st.columns(3)
    col1.metric("📺 YouTube", stats["youtube"])
    col2.metric("🐙 GitHub", stats["github"])
    col3.metric("🌐 Web", stats["web"])
    
    st.divider()
    
    # Top topics by source
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔥 Top YouTube Topics")
        yt_topics = get_all_topics(source_filter="youtube", limit=5)
        for t in yt_topics:
            st.markdown(f"**{t['name'][:35]}** - Score: `{t['score_total']:.2f}` - Views: `{t.get('views', 0):,}`")
    
    with col2:
        st.subheader("⭐ Top GitHub Topics")
        gh_topics = get_all_topics(source_filter="github", limit=5)
        for t in gh_topics:
            st.markdown(f"**{t['name'][:35]}** - Score: `{t['score_total']:.2f}` - Stars: `{t.get('stars', 0):,}`")
    
    st.divider()
    
    # Overall top pick
    all_topics = get_ranked_topics(limit=1)
    if all_topics:
        top = all_topics[0]
        st.success(f"🎯 **Top Pick:** {top['name']} (Score: {top['score_total']:.2f}) - [View Source]({top.get('source_url', '#')})")

# Browse Topics Page
elif page == "Browse Topics":
    st.title("🔍 Browse Topics")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    source_filter = col1.selectbox("Source", ["All", "YouTube", "GitHub", "Web"])
    status_filter = col2.selectbox("Status", ["All", "New", "Covered"])
    limit = col3.slider("Results", 10, 200, 50)
    
    topics = get_all_topics(source_filter, status_filter, limit)
    
    if topics:
        # Convert to dataframe for display
        df = pd.DataFrame(topics)
        df = df[["name", "source", "score_total", "views", "stars", "status", "source_url"]]
        df.columns = ["Topic", "Source", "Score", "Views", "Stars", "Status", "URL"]
        df["Views"] = df["Views"].fillna(0).astype(int)
        df["Stars"] = df["Stars"].fillna(0).astype(int)
        
        st.dataframe(
            df,
            column_config={
                "URL": st.column_config.LinkColumn("URL"),
                "Score": st.column_config.NumberColumn("Score", format="%.2f"),
                "Views": st.column_config.NumberColumn("Views", format="%d"),
                "Stars": st.column_config.NumberColumn("Stars", format="%d"),
            },
            hide_index=True,
            use_container_width=True
        )
        
        # Topic detail expander
        st.divider()
        selected_topic = st.selectbox("Select topic for details", [t["name"] for t in topics])
        
        if selected_topic:
            topic = get_topic_by_slug(slugify(selected_topic))
            if topic:
                col1, col2 = st.columns([2, 1])
                
                with col1:
                    st.subheader(topic["name"])
                    st.write(topic.get("description", "No description")[:500])
                    if topic.get("source_url"):
                        st.markdown(f"[🔗 View Source]({topic['source_url']})")
                
                with col2:
                    st.markdown("**Scores:**")
                    st.write(f"- Total: `{topic['score_total']:.2f}`")
                    st.write(f"- Recency: `{topic['score_recency']:.2f}`")
                    st.write(f"- Engagement: `{topic['score_engagement']:.2f}`")
                    st.write(f"- Demoability: `{topic['score_demoability']:.2f}`")
                    st.write(f"- Novelty: `{topic['score_novelty']:.2f}`")
                    st.write(f"- Accessibility: `{topic['score_accessibility']:.2f}`")
                
                # Action buttons
                col1, col2 = st.columns(2)
                if col1.button("✅ Mark as Covered"):
                    mark_covered(slugify(selected_topic))
                    st.success(f"Marked '{selected_topic}' as covered!")
                    st.rerun()
                
                if col2.button("🎬 Generate Content"):
                    st.session_state["generate_topic"] = selected_topic
                    st.switch_page = "Generate Content"
    else:
        st.info("No topics found. Run a scan first!")

# Generate Content Page
elif page == "Generate Content":
    st.title("🎬 Generate Content")
    
    topics = get_ranked_topics(limit=50)
    topic_names = [t["name"] for t in topics]
    
    # Pre-select topic if coming from browse
    default_idx = 0
    if "generate_topic" in st.session_state:
        try:
            default_idx = topic_names.index(st.session_state["generate_topic"])
        except ValueError:
            pass
    
    selected = st.selectbox("Select Topic", topic_names, index=default_idx)
    
    if selected:
        topic = get_topic_by_slug(slugify(selected))
        
        if topic:
            st.info(f"**Source:** {topic['source']} | **Score:** {topic['score_total']:.2f}")
            st.write(topic.get("description", "")[:300])
            
            if st.button("🚀 Generate Script, Diagram & Environment", type="primary"):
                with st.spinner("Generating content with LLM... (this may take a minute)"):
                    output = generate_content(selected)
                    st.success("Content generated!")
                    
                    # Show output path
                    output_dir = Path("output") / slugify(selected)
                    st.write(f"📁 Output saved to: `{output_dir}`")
            
            # Display existing content if available
            output_dir = Path("output") / slugify(selected)
            
            if output_dir.exists():
                st.divider()
                st.subheader("📄 Generated Content")
                
                tabs = st.tabs(["Script", "Diagram Spec", "Environment"])
                
                script_file = output_dir / "script.md"
                if script_file.exists():
                    with tabs[0]:
                        st.markdown(script_file.read_text(encoding="utf-8"))
                
                diagram_file = output_dir / "diagram_spec.md"
                if diagram_file.exists():
                    with tabs[1]:
                        st.markdown(diagram_file.read_text(encoding="utf-8"))
                
                env_file = output_dir / "environment_spec.md"
                if env_file.exists():
                    with tabs[2]:
                        st.markdown(env_file.read_text(encoding="utf-8"))

# Run Scan Page
elif page == "Run Scan":
    st.title("🔄 Run Scan")
    
    st.write("Scan YouTube, GitHub, and web sources for new AI topics.")
    
    col1, col2 = st.columns(2)
    skip_llm = col1.checkbox("Skip LLM scoring (faster)", value=False)
    skip_web = col2.checkbox("Skip web sources", value=False)
    
    st.warning("⚠️ Full scan with LLM scoring can take 5-10 minutes depending on number of sources.")
    
    if st.button("🚀 Start Scan", type="primary"):
        with st.spinner("Scanning sources... This may take a while."):
            output = run_scan(skip_llm, skip_web)
        
        st.success("Scan complete!")
        
        with st.expander("View scan output"):
            st.code(output)
        
        st.rerun()

# Export Page
elif page == "Export":
    st.title("📤 Export Data")
    
    topics = get_all_topics(limit=500)
    
    if topics:
        df = pd.DataFrame(topics)
        
        col1, col2 = st.columns(2)
        
        # CSV Export
        with col1:
            st.subheader("📄 Export as CSV")
            csv = df.to_csv(index=False)
            st.download_button(
                "Download CSV",
                csv,
                file_name=f"ai_topics_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
        
        # JSON Export
        with col2:
            st.subheader("📋 Export as JSON")
            json_data = df.to_json(orient="records", indent=2)
            st.download_button(
                "Download JSON",
                json_data,
                file_name=f"ai_topics_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json"
            )
        
        st.divider()
        st.subheader("Preview")
        st.dataframe(df.head(20), use_container_width=True)
    else:
        st.info("No topics to export. Run a scan first!")

# Footer
st.sidebar.divider()
st.sidebar.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")