import streamlit as st
import requests
import os

st.set_page_config(page_title="Settings & Diagnostics", page_icon="⚙️", layout="wide")
st.title("System Diagnostics")
st.markdown("Check the health of the FastAPI backend and external integrations.")

API_BASE_URL = "http://localhost:8000"

st.subheader("Backend Health")
try:
    res = requests.get(f"{API_BASE_URL}/health")
    if res.status_code == 200:
        st.success("✅ FastAPI Backend is Online")
    else:
        st.error(f"❌ Backend returned status {res.status_code}")
except Exception as e:
    st.error(f"❌ Cannot connect to FastAPI backend: {e}")
    
st.subheader("Knowledge Base Statistics")
try:
    stats_res = requests.get(f"{API_BASE_URL}/api/stats")
    if stats_res.status_code == 200:
        stats = stats_res.json()
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric(label="Processed Documents", value=stats.get("completed_documents", 0))
        with col2:
            st.metric(label="Graph Nodes", value=stats.get("graph_nodes", 0))
        with col3:
            st.metric(label="Graph Relations", value=stats.get("graph_relations", 0))
    else:
        st.warning("Stats endpoint returned a non-200 status.")
except Exception as e:
    st.error(f"Cannot connect to stats endpoint: {e}")

st.divider()

st.subheader("Environment Variables")
neo4j_uri = os.environ.get("NEO4J_URI", "Not Set")
neo4j_user = os.environ.get("NEO4J_USERNAME", "Not Set")
gemini_key = os.environ.get("GEMINI_API_KEY", "Not Set")

st.markdown(f"""
- **NEO4J_URI**: `{neo4j_uri}`
- **NEO4J_USERNAME**: `{neo4j_user}`
- **GEMINI_API_KEY**: `{"*" * 10 if gemini_key != "Not Set" else "Not Set"}`
""")

if neo4j_uri == "Not Set" or gemini_key == "Not Set":
    st.warning("⚠️ Missing critical environment variables. The backend will likely fail during processing.")
else:
    st.info("Environment variables look good.")
