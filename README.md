# 📄 Document Analyzer — Agentic RAG Chat App

Chat with your project documents using OpenAI GPT-4o or Google Gemini.
Upload PDFs, Word docs, Excel spreadsheets, or plain text files and get instant,
cited answers powered by a Retrieval-Augmented Generation (RAG) pipeline.

---

## ✨ Features

- **Multi-format support** — PDF, DOCX, XLSX, TXT, Markdown
- **Dual LLM** — Switch between OpenAI GPT-4o, Gemini 1.5 Pro, and Gemini 1.5 Flash
- **Streamed responses** — Tokens appear in real time as the model generates them
- **Source citations** — Every answer links back to the exact document chunk used
- **Persistent index** — ChromaDB stores your embeddings between sessions
- **Clean Streamlit UI** — No frontend build step required

---

## 🏗️ Architecture

```
User uploads files
      ↓
Document Loader  →  PDF / DOCX / XLSX / TXT parsers
      ↓
Text Splitter    →  RecursiveCharacterTextSplitter (1000 chars, 150 overlap)
      ↓
Embeddings       →  OpenAI text-embedding-3-small
      ↓
Vector Store     →  ChromaDB (persisted to ./chroma_db/)
      ↓
User asks question
      ↓
Retriever        →  Top-5 most relevant chunks (similarity threshold: 0.3)
      ↓
LLM (switchable) →  GPT-4o  /  Gemini 1.5 Pro  /  Gemini 1.5 Flash
      ↓
Streamed answer  →  Streamlit chat UI  +  source citations
```

---

## 🚀 Setup & Run

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API keys

**Option A — .env file (recommended):**
```bash
cp .env.example .env
# Edit .env and add your keys
```

**Option B — Streamlit sidebar:**
Enter your keys directly in the app's sidebar — no file needed.

### 3. Run the app

```bash
streamlit run app.py
```

The app opens at **http://localhost:8501** in your browser.

---

## 🔑 API Keys

| Key | Where to get it | Required for |
|-----|----------------|--------------|
| `OPENAI_API_KEY` | https://platform.openai.com/api-keys | GPT-4o **and** document embeddings (always required) |
| `GOOGLE_API_KEY` | https://aistudio.google.com/app/apikey | Gemini models only |

> **Note:** Even when using Gemini as the LLM, an OpenAI key is still required because
> document embeddings are generated with `text-embedding-3-small`.

---

## 📁 Project Structure

```
DocumentAnalyzer/
├── app.py                  # Streamlit application (main entry point)
├── requirements.txt        # Python dependencies
├── .env.example            # API key template
├── README.md               # This file
├── chroma_db/              # Auto-created: ChromaDB persistent storage
└── src/
    ├── __init__.py
    ├── document_loader.py  # Parse PDF, DOCX, XLSX, TXT/MD → LangChain Documents
    ├── vector_store.py     # ChromaDB CRUD + retriever factory
    ├── llm_manager.py      # OpenAI & Gemini LLM factory
    └── rag_chain.py        # RAG pipeline (LangChain LCEL)
```

---

## 💡 Usage Tips

- **Index once, ask many:** After indexing, documents stay in ChromaDB across restarts.
- **Add more docs:** Upload additional files and click "Index Documents" again — they are
  appended to the existing index without re-processing old files.
- **Clear & restart:** Use "Clear Index" in the sidebar to wipe the vector store and start fresh.
- **Switch LLMs freely:** You can change the model mid-conversation without re-indexing.

---

## 🛠️ Customisation

| Parameter | Location | Default |
|-----------|----------|---------|
| Chunk size | `document_loader.py → chunk_documents()` | 1000 chars |
| Chunk overlap | `document_loader.py → chunk_documents()` | 150 chars |
| Top-k retrieval | `vector_store.py → get_retriever()` | 5 chunks |
| Score threshold | `vector_store.py → get_retriever()` | 0.3 |
| LLM temperature | `llm_manager.py → get_llm()` | 0.2 |
| System prompt | `rag_chain.py → SYSTEM_PROMPT` | See file |
