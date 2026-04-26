# Document Analyzer — Project Documentation

**Version:** 1.0  
**Stack:** Python 3.12+, Streamlit, LangChain, ChromaDB, OpenAI / Google Gemini  
**Languages Supported:** English, German (and 50+ via multilingual embeddings)

---

## 1. Project Overview

Document Analyzer is an agentic Retrieval-Augmented Generation (RAG) application that allows users to upload project documents and have intelligent, bilingual conversations with their contents. The system automatically parses documents, generates vector embeddings, and uses large language models to answer questions — always responding in both German and English.

### Key Capabilities

- Upload and index PDF, DOCX, XLSX, TXT, and Markdown files
- Scanned PDFs are processed via OCR (pytesseract + pdf2image)
- Chat with documents in German or English — answers always appear in both languages
- Switch between OpenAI GPT-4o and Google Gemini 2.5/2.0/1.5 without re-indexing
- Persistent vector store survives application restarts
- Free multilingual embeddings via HuggingFace (no OpenAI key required for embeddings)
- Source citations on every answer showing the exact document and page

---

## 2. Architecture

### High-Level Flow

```
User Uploads Files
      ↓
Document Loader (PDF / DOCX / XLSX / TXT / MD)
      ↓
Text Chunker (1000 chars, 150 overlap)
      ↓
Embedding Model (OpenAI or HuggingFace multilingual)
      ↓
ChromaDB Vector Store (persistent, local)

                    ↕

User Asks Question
      ↓
Query Embedding → Similarity Search (top-6 chunks)
      ↓
RAG Prompt Builder (context + system instructions)
      ↓
LLM (GPT-4o / Gemini 2.5 Flash / Gemini 2.0 / Gemini 1.5)
      ↓
Streamed Bilingual Answer (🇩🇪 German + 🇬🇧 English)
+ Source Citations
```

### Module Breakdown

| Module | File | Responsibility |
|--------|------|----------------|
| UI | `app.py` | Streamlit chat interface, sidebar controls, session state |
| Document Loader | `src/document_loader.py` | Parse PDF/DOCX/XLSX/TXT/MD into LangChain Documents |
| Vector Store | `src/vector_store.py` | ChromaDB setup, indexing, retrieval, error recovery |
| LLM Manager | `src/llm_manager.py` | Factory for OpenAI and Gemini chat models |
| RAG Chain | `src/rag_chain.py` | LCEL pipeline: retrieve → prompt → LLM → stream |

---

## 3. Module Reference

### 3.1 `src/document_loader.py`

**`load_document(file_path, file_bytes)`**
Detects the file extension and dispatches to the appropriate parser.

**`chunk_documents(documents, chunk_size=1000, chunk_overlap=150)`**
Splits parsed documents into overlapping text chunks using `RecursiveCharacterTextSplitter`.

**OCR fallback for scanned PDFs**
Pages with no extractable text are automatically sent to `_ocr_pdf_pages()`, which uses `pdf2image` to convert pages to images and `pytesseract` to extract text. Requires `brew install tesseract poppler`.

**Supported extensions:** `.pdf`, `.docx`, `.xlsx`, `.xls`, `.txt`, `.md`

---

### 3.2 `src/vector_store.py`

**`get_embeddings(openai_api_key, gemini_api_key)`**
Returns the best available embedding model:
- If `openai_api_key` is provided: `text-embedding-3-small` (OpenAI)
- Otherwise: `paraphrase-multilingual-MiniLM-L12-v2` (HuggingFace, free, multilingual)

**`get_vector_store(openai_api_key, gemini_api_key, persist_directory)`**
Creates or loads a ChromaDB collection from disk.

**`add_documents(vector_store, documents, ...)`**
Inserts chunks into ChromaDB. Includes automatic recovery: if the database is read-only or corrupt, it wipes and recreates the store before retrying.

**`get_retriever(vector_store, top_k=6)`**
Returns a LangChain retriever using cosine similarity search (no score threshold, ensuring results are always returned).

**`clear_vector_store(persist_directory)`**
Deletes the ChromaDB folder. Force-sets file permissions first to handle locked/readonly states.

---

### 3.3 `src/llm_manager.py`

**`get_llm(provider, openai_api_key, gemini_api_key, temperature, streaming)`**
Returns a LangChain `BaseChatModel`. Supported providers:

| Display Name | Model ID | Provider |
|---|---|---|
| Google Gemini 2.5 Flash | `gemini-2.5-flash` | Google |
| Google Gemini 2.0 Flash | `gemini-2.0-flash` | Google |
| Google Gemini 1.5 Pro | `gemini-1.5-pro` | Google |
| Google Gemini 1.5 Flash | `gemini-1.5-flash` | Google |
| OpenAI GPT-4o | `gpt-4o` | OpenAI |

---

### 3.4 `src/rag_chain.py`

**`build_rag_chain(retriever, llm)`**
Constructs the full RAG pipeline using LangChain Expression Language (LCEL):
```
{ context: retriever | format_docs, question: passthrough }
  → prompt template
  → LLM
  → StrOutputParser
```

**`stream_answer(chain, question)`**
Generator that yields response tokens from the chain for real-time streaming.

**System Prompt**
The system prompt instructs the LLM to always respond in both German and English, using the format:
```
🇩🇪 Deutsch: <German answer>
🇬🇧 English: <English answer>
```

---

## 4. Configuration

### Environment Variables (`.env`)

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Optional | Enables GPT-4o as LLM and OpenAI embeddings |
| `GOOGLE_API_KEY` | Optional | Enables all Gemini models |

At least one key must be set. If only `GOOGLE_API_KEY` is set, HuggingFace embeddings are used automatically.

### Tunable Parameters

| Parameter | Location | Default | Effect |
|---|---|---|---|
| Chunk size | `document_loader.py` | 1000 | Larger = more context per chunk |
| Chunk overlap | `document_loader.py` | 150 | Higher = fewer gaps between chunks |
| Top-k retrieval | `vector_store.py` | 6 | More chunks = richer context, slower |
| LLM temperature | `llm_manager.py` | 0.2 | Lower = more deterministic answers |
| ChromaDB path | `vector_store.py` | `./chroma_db` | Change for shared storage |

---

## 5. Data Flow Details

### Indexing Pipeline

1. User uploads file(s) via Streamlit file uploader
2. `_index_documents()` reads bytes using `uf.getvalue()` (safe for multiple reads)
3. `load_document()` routes to the correct parser based on extension
4. For PDFs: text extraction first; pages with no text → OCR
5. Parsed content → `chunk_documents()` → list of `Document` objects with metadata
6. `get_vector_store()` initialises ChromaDB with the appropriate embedding model
7. `add_documents()` upserts chunks with auto-recovery on read-only errors
8. Success/error messages persisted in `st.session_state` (survive Streamlit reruns)

### Query Pipeline

1. User types a question in the chat input
2. `get_retriever()` performs cosine similarity search → top-6 chunks
3. `_format_docs()` formats chunks with `[source (page N)]` headers
4. `build_rag_chain()` assembles the prompt with retrieved context
5. `stream_answer()` yields tokens → displayed character-by-character in Streamlit
6. `get_source_documents()` fetches chunks for the citation expander

---

## 6. Error Handling

| Error | Handling |
|---|---|
| Read-only ChromaDB | Auto-detected, DB wiped and recreated, insert retried |
| Empty PDF (scanned) | Automatic OCR fallback (requires tesseract + poppler) |
| No text extracted from file | Warning shown, file skipped, others continue |
| Invalid API key | Clear error message shown in sidebar |
| LLM model not found | Error shown in chat, other models remain available |
| Missing embedding library | ImportError caught, user shown install instructions |

---

## 7. File Structure

```
DocumentAnalyzer/
├── app.py                   # Streamlit application (entry point)
├── requirements.txt         # Python dependencies
├── .env.example             # API key template
├── .streamlit/
│   └── config.toml          # Disables file watcher (eliminates warnings)
├── chroma_db/               # Auto-created: vector store data
├── src/
│   ├── __init__.py
│   ├── document_loader.py   # Document parsing + chunking
│   ├── vector_store.py      # ChromaDB + embeddings
│   ├── llm_manager.py       # LLM factory
│   └── rag_chain.py         # RAG pipeline
├── venv/                    # Virtual environment (not committed)
└── docs/
    ├── flowchart.md         # Mermaid system flowchart
    ├── document_analyzer_demo.pptx
    ├── project_documentation.md  # This file
    ├── setup_guide.md
    └── README.md            # GitHub README
```

---

## 8. Dependencies

```
streamlit>=1.35.0
openai>=1.30.0
google-generativeai>=0.7.0
langchain>=0.2.0
langchain-core>=0.2.0
langchain-text-splitters>=0.2.0
langchain-openai>=0.1.8
langchain-google-genai>=1.0.6
langchain-community>=0.2.0
langchain-chroma>=0.1.1
chromadb>=0.5.0
pypdf>=4.2.0
python-docx>=1.1.0
openpyxl>=3.1.2
pandas>=2.2.0
python-dotenv>=1.0.0
tiktoken>=0.7.0
fastembed>=0.2.0

# Optional (OCR for scanned PDFs):
pytesseract
pdf2image
```

System dependencies for OCR: `brew install tesseract poppler` (macOS)
