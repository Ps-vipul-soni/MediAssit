# 🏥 MediAssist AI

**Intelligent Medical Knowledge Assistant** — a Hybrid Graph RAG system that answers medical questions strictly from documents you provide, with fully traceable, explainable answers.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.41-FF4B4B.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)
![Neo4j](https://img.shields.io/badge/Neo4j-5.27-018bff.svg)

---

## Overview

MediAssist AI lets you upload trusted medical documents (PDFs) and ask natural-language questions about them. Unlike a typical RAG chatbot, it fuses two retrieval strategies:

- **Vector RAG** — semantic chunk retrieval over document text (ChromaDB)
- **Graph RAG** — deterministic entity and relationship traversal (Neo4j)

Combining both means answers aren't just "semantically close" text — they're backed by explicit, queryable relationships between medical entities (diseases, medicines, symptoms, pathogens, and more). The assistant is built to **abstain** rather than hallucinate: if the answer isn't in the uploaded documents, it says so.

> This is an educational / clinical knowledge retrieval tool, **not a diagnostic system**. It does not give medical advice.

## Key Features

- **Hybrid RAG Architecture** — merges ChromaDB semantic search with Neo4j graph traversal for each query
- **Automated Medical Entity Extraction** — pulls diseases, medicines, symptoms, pathogens, and more out of raw PDFs and links them into a knowledge graph
- **Interactive Knowledge Graph Visualization** — explore entity relationships directly in the browser (NetworkX + PyVis)
- **Traceable Answers** — every generated answer links back to the exact graph paths and document chunks it came from
- **Built-in Abstention** — the model is strictly prompted to say "I don't know" when the uploaded documents don't contain the answer, to minimize hallucination
- **Isolated Evaluation Module** — a Ragas-based evaluation suite (context precision/recall, faithfulness, answer correctness) compares the Hybrid Graph RAG pipeline against a Vector-only baseline, surfaced through its own Streamlit dashboard page with a "Run Evaluation" button — kept fully separate from the core app so it never touches production code paths

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend API | FastAPI |
| LLM (generation) | Google Gemini 3.1 Flash Lite |
| Embeddings | Google Gemini Embedding 2 |
| Graph store | Neo4j |
| Vector store | ChromaDB |
| Document processing | PyMuPDF, LangChain |
| Graph ops & visualization | NetworkX, PyVis |
| Evaluation | Ragas |

## Architecture

```
                       ┌────────────────────┐
   PDF Upload ───────► │  Entity Extraction  │
                       │  (app/entities/)    │
                       └─────────┬───────────┘
                                 │
                 ┌───────────────┴───────────────┐
                 ▼                               ▼
        ┌────────────────┐               ┌───────────────┐
        │   Neo4j Graph   │               │   ChromaDB     │
        │ (app/graph/)    │               │ (vector store) │
        └────────┬────────┘               └───────┬────────┘
                 │                                 │
                 └───────────────┬─────────────────┘
                                 ▼
                     ┌───────────────────────┐
                     │   Hybrid Retrieval     │
                     │  (app/retrieval/)      │
                     └───────────┬────────────┘
                                 ▼
                     ┌───────────────────────┐
                     │  Gemini Generation     │
                     │  (app/generation/)     │
                     └───────────┬────────────┘
                                 ▼
                     ┌───────────────────────┐
                     │  Streamlit UI          │
                     │  (app/ui/)             │
                     └───────────────────────┘
```

## Entity Schema

Extracted entities are normalized into a fixed graph schema so the same real-world concept always resolves to a single node.

- **Node labels:** `Disease`, `Medicine`, `Symptom`, `Organ`, `Test`, `Procedure`, `SideEffect`, `Condition`, `RiskFactor`, `Pathogen`, `Vaccine`
- **Relationship types:** `HAS_SYMPTOM`, `TREATED_BY`, `DIAGNOSED_BY`, `CAUSED_BY`, `AFFECTS`, `HAS_SIDE_EFFECT`, `INTERACTS_WITH`, `CONTRAINDICATED_FOR`, `HAS_RISK_FACTOR`, `PREVENTED_BY`, `COMPLICATION`
- **Every node carries:** `canonical_name`, `source_doc_ids[]`, `first_seen_page`

Mentions are resolved to a `canonical_name` via case-folding plus a fixed synonym map before a new node is created. See [`SCHEMA.md`](./SCHEMA.md) for full details, including known v1 limitations around unlisted phrasing variants.

## Getting Started

### Prerequisites

- Python 3.11+
- A running Neo4j instance (local or hosted)
- A Google Gemini API key

### 1. Clone the repo

```bash
git clone https://github.com/Ps-vipul-soni/MediAssit.git
cd MediAssit
```

### 2. Configure environment variables

Copy the example env file and fill in your credentials:

```bash
cp .env.example .env
```

```
GEMINI_API_KEY=your_google_gemini_key_here
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password_here
```

> ChromaDB runs locally in the `data/` directory and needs no credentials.

### 3. Install dependencies

```bash
python -m venv venv
# Windows
.\venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 4. Start the backend (FastAPI)

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.

### 5. Start the frontend (Streamlit)

In a second terminal (with the virtual environment activated):

```bash
streamlit run app/ui/streamlit_app.py
```

The app opens automatically at `http://localhost:8501`.

## Running Tests

```bash
pytest tests/
```

## Project Structure

```
MediAssit/
├── app/
│   ├── entities/     # Medical entity & relationship extraction from raw text
│   ├── graph/         # Neo4j connection, graph building, Cypher querying
│   ├── retrieval/     # Hybrid RAG logic — merges vector + graph search results
│   ├── generation/    # Prompt construction and Gemini LLM calls
│   └── ui/            # Streamlit frontend and dashboard pages
├── data/               # Local ChromaDB store, SQLite history, generated PyVis graphs
├── tests/              # Test suite
├── .env.example        # Environment variable template
├── requirements.txt     # Python dependencies
├── reset_jobs.py        # Utility to reset background/processing jobs
├── SCHEMA.md            # Full entity/relationship schema reference
└── README.md
```

## Disclaimer

MediAssist AI is an educational and informational tool. It is **not** a substitute for professional medical advice, diagnosis, or treatment. Always consult a qualified healthcare provider with questions about a medical condition.

## License

_Add a license (e.g. MIT) here if you intend this project to be reused by others._
