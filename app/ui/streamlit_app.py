import streamlit as st
import sys
import os

# Add the project root to sys.path so we can import app config if needed
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

st.set_page_config(
    page_title="MediAssist AI",
    page_icon="⚕️",
    layout="wide",
)

st.title("MediAssist AI - Hybrid Graph RAG")
st.markdown("""
Welcome to **MediAssist AI**, a medical knowledge assistant powered by a Hybrid Graph Retrieval-Augmented Generation (RAG) architecture.

### How it works
This system combines **Vector Search (ChromaDB)** with **Knowledge Graph Traversal (Neo4j)** to provide highly accurate, explainable, and grounded medical answers. 

### Navigation
👈 Use the sidebar to navigate between features:
- **Upload Documents**: Ingest medical textbooks and manuals (PDFs) into the knowledge base.
- **Ask Questions**: Ask medical questions and receive grounded answers with corroborating vector and graph evidence.
- **History**: Review past Q&A interactions.
- **Settings**: Verify system health and configuration.
""")

st.info("To get started, head over to **Upload Documents** to index your first medical PDF!")
