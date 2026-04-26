# 📄 Document Analyzer

> **Chat with your project documents using AI — in German and English.**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![LangChain](https://img.shields.io/badge/LangChain-0.2%2B-1C3C3C?logo=langchain)](https://langchain.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Persistent-orange)](https://www.trychroma.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An **agentic RAG (Retrieval-Augmented Generation)** application that indexes your project documents and lets you ask questions about them in natural language. Every answer is provided in both **🇩🇪 German** and **🇬🇧 English**, regardless of which language you ask in.

---

## ✨ Features

- **Multi-format document support** — PDF (with OCR for scanned files), Word (.docx), Excel (.xlsx), plain text and Markdown
- **Dual LLM** — Switch between OpenAI GPT-4o and Google Gemini 2.5 Flash / 2.0 Flash / 1.5 Pro mid-conversation
- **Always bilingual** — Every answer shown in German 🇩🇪 and English 🇬🇧 automatically
- **Free local embeddings** — HuggingFace `paraphrase-multilingual-MiniLM-L12-v2` (no OpenAI key needed for embeddings)
- **Persistent vector store** — ChromaDB saves your indexed documents between sessions
- **Source citations** — Every answer links to the exact document page it came from
- **Real-time streaming** — Responses stream token-by-token as the LLM generates them
- **Auto error recovery** — Corrupted ChromaDB is automatically detected, wiped, and rebuilt

---

## 🖥️ Screenshots

| Chat Interface | Bilingual Answer |
|---|---|
| *Upload documents and chat in any language* | *Always shown in 🇩🇪 German + 🇬🇧 English* |

---

## 🏗️ Architecture

```
Documents (PDF/DOCX/XLSX/TXT/MD)
        ↓
  Document Loader  →  OCR fallback for scanned PDFs
        ↓
  Text Chunker     →  1000 chars, 150 overlap
        ↓
  Embeddings       →  HuggingFace multilingual (free) or OpenAI
        ↓
  ChromaDB         →  Persistent local vector store
        ↕
  User Question    →  Embed → Retrieve top-6 chunks
        ↓
  RAG Chain        →  LangChain LCEL prompt builder
        ↓
  LLM              →  GPT-4o / Gemini 2.5 Flash (switchable)
        ↓
  Streamed Answer  →  🇩🇪 Deutsch + 🇬🇧 English + 📎 Citations
```

---

## 🚀 Quick Start

### 1. Clone & set up

```bash
git clone https://github.com/your-username/DocumentAnalyzer.git
cd DocumentAnalyzer
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install fastembed
```

### 2. Configure API keys

```bash
cp .env.example .env
# Edit .env and add your keys
```

```env
OPENAI_API_KEY=sk-...       # For GPT-4o (optional)
GOOGLE_API_KEY=AIza...      # For Gemini (recommended)
```

> You only need **one** key. With only a Gemini key, free HuggingFace embeddings are used automatically.

### 3. Run

```bash
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## 📁 Project Structure

```
DocumentAnalyzer/
├── app.py                   # Streamlit chat application
├── requirements.txt
├── .env.example
├── .streamlit/
│   └── config.toml          # Suppresses third-party warnings
├── src/
│   ├── document_loader.py   # PDF/DOCX/XLSX/TXT parser + OCR
│   ├── vector_store.py      # ChromaDB + embeddings + recovery
│   ├── llm_manager.py       # OpenAI & Gemini LLM factory
│   └── rag_chain.py         # LangChain RAG pipeline
└── docs/
    ├── flowchart.md          # System architecture diagrams
    ├── document_analyzer_demo.pptx
    ├── project_documentation.md
    ├── setup_guide.md
    └── README.md             # This file
```

---

## 🔑 API Keys

| Key | Where to get | Used for |
|---|---|---|
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | GPT-4o LLM + OpenAI embeddings |
| `GOOGLE_API_KEY` | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) | All Gemini models |

---

## 📦 Supported LLMs

| Model | Provider | Notes |
|---|---|---|
| Gemini 2.5 Flash | Google | Recommended — fast, large context |
| Gemini 2.0 Flash | Google | Stable, efficient |
| Gemini 1.5 Pro | Google | High quality |
| Gemini 1.5 Flash | Google | Fast & cheap |
| GPT-4o | OpenAI | Highest quality |

---

## 📄 Supported File Formats

| Format | Extension | Notes |
|---|---|---|
| PDF | `.pdf` | Text PDFs extract directly; scanned PDFs use OCR |
| Word | `.docx` | Full paragraph + table extraction |
| Excel | `.xlsx` `.xls` | All sheets indexed |
| Text | `.txt` `.md` | Unicode supported |

### OCR for Scanned PDFs (optional)

```bash
brew install tesseract poppler       # macOS
sudo apt-get install tesseract-ocr poppler-utils  # Ubuntu
pip install pytesseract pdf2image
```

---

## ⚙️ Configuration

Key tunable parameters in the source files:

| Parameter | File | Default | Description |
|---|---|---|---|
| Chunk size | `document_loader.py` | `1000` | Characters per chunk |
| Chunk overlap | `document_loader.py` | `150` | Overlap between chunks |
| Top-k retrieval | `vector_store.py` | `6` | Chunks retrieved per query |
| LLM temperature | `llm_manager.py` | `0.2` | Response randomness |
| ChromaDB path | `vector_store.py` | `./chroma_db` | Vector store location |

---

## 🌍 Multilingual Support

The app uses `paraphrase-multilingual-MiniLM-L12-v2` which supports 50+ languages. The system prompt instructs the LLM to always respond with:

```
🇩🇪 Deutsch: <full answer in German>
🇬🇧 English: <full answer in English>
```

This applies regardless of the language the question is asked in, or the language of the uploaded documents.

---

## 🛠️ Troubleshooting

| Issue | Fix |
|---|---|
| `externally-managed-environment` | Use a virtual environment (see Quick Start) |
| `ModuleNotFoundError: langchain.schema` | `pip install langchain-core langchain-text-splitters` |
| ChromaDB readonly error | `rm -rf chroma_db` then re-index (auto-recovery also built in) |
| Gemini 404 model not found | Ensure model is `gemini-2.5-flash` (no preview suffix) |
| Scanned PDF — no text extracted | Install tesseract + pdf2image (see OCR section) |
| `torchvision` warnings | Already suppressed by `.streamlit/config.toml` |

---

## 📚 Documentation

Full documentation is in the [`docs/`](docs/) folder:

- [`flowchart.md`](docs/flowchart.md) — System architecture diagrams (Mermaid)
- [`project_documentation.md`](docs/project_documentation.md) — Technical reference
- [`setup_guide.md`](docs/setup_guide.md) — New system configuration guide
- [`document_analyzer_demo.pptx`](docs/document_analyzer_demo.pptx) — Demo presentation

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m 'Add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgements

Built with [LangChain](https://langchain.com) · [ChromaDB](https://www.trychroma.com) · [Streamlit](https://streamlit.io) · [OpenAI](https://openai.com) · [Google Gemini](https://ai.google.dev) · [HuggingFace](https://huggingface.co)
