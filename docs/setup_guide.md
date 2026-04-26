# Document Analyzer — Setup Guide for a New System

Follow these steps to get the app running from scratch on any Mac, Linux, or Windows machine.

---

## Prerequisites

| Requirement | Minimum Version | Check Command |
|---|---|---|
| Python | 3.11+ | `python3 --version` |
| Node.js | Not required (runtime only) | — |
| Git | Any | `git --version` |
| Homebrew (macOS) | Any | `brew --version` |

---

## Step 1 — Clone the Repository

```bash
git clone https://github.com/your-username/DocumentAnalyzer.git
cd DocumentAnalyzer
```

Or if you received the project as a zip, extract it and open a terminal inside the folder.

---

## Step 2 — Create a Virtual Environment

**macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate
```

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

You should see `(venv)` appear in your terminal prompt.

---

## Step 3 — Install Python Dependencies

```bash
pip install -r requirements.txt
```

This installs Streamlit, LangChain, ChromaDB, all parsers, and embedding libraries. It may take 2–5 minutes on first run.

---

## Step 4 — Install HuggingFace Embedding Support

```bash
pip install fastembed
```

This enables free multilingual embeddings (no API key needed for embeddings).

---

## Step 5 — Configure API Keys

Copy the example file and fill in your keys:

```bash
cp .env.example .env
```

Open `.env` in any text editor:

```env
# Required for GPT-4o as LLM (also enables OpenAI embeddings)
OPENAI_API_KEY=sk-...

# Required for Gemini models (Gemini 2.5 Flash recommended)
GOOGLE_API_KEY=AIza...
```

**You only need one key to start.** If you only have a Gemini key, the app uses free HuggingFace embeddings automatically.

### Where to get API keys:

| Key | URL |
|---|---|
| OpenAI | https://platform.openai.com/api-keys |
| Google Gemini | https://aistudio.google.com/app/apikey |

---

## Step 6 — (Optional) Install OCR Support for Scanned PDFs

If you need to process image-based / scanned PDF files:

**macOS:**
```bash
brew install tesseract poppler
pip install pytesseract pdf2image
```

**Ubuntu / Debian:**
```bash
sudo apt-get install tesseract-ocr poppler-utils
pip install pytesseract pdf2image
```

**Windows:**
1. Download Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki
2. Install Poppler from: https://github.com/oschwartz10612/poppler-windows/releases
3. Add both to your system PATH
4. Then: `pip install pytesseract pdf2image`

For German OCR support, install the German language pack:
```bash
brew install tesseract-lang   # macOS
sudo apt-get install tesseract-ocr-deu  # Ubuntu
```

---

## Step 7 — Run the Application

```bash
streamlit run app.py
```

The app will open automatically in your browser at:
```
http://localhost:8501
```

---

## Step 8 — Using the App

1. **Enter API Keys** — click the 🔑 API Keys expander in the sidebar and paste your key(s), then click 💾 Save Keys
2. **Select LLM** — choose from the dropdown (Gemini 2.5 Flash recommended)
3. **Upload Documents** — drag and drop or click the upload area (PDF, DOCX, XLSX, TXT, MD)
4. **Index Documents** — click the red ⚡ Index Documents button and wait for the success message
5. **Chat** — type your question in English or German — answers always appear in both languages

---

## Restarting Later

```bash
cd DocumentAnalyzer
source venv/bin/activate     # macOS/Linux
# or: venv\Scripts\activate  # Windows
streamlit run app.py
```

Your previously indexed documents are stored in `chroma_db/` and will be available immediately.

---

## Troubleshooting

### `pip: command not found`
Use `pip3` or `python3 -m pip` instead.

### `externally-managed-environment` error
You must use a virtual environment (Step 2). Do not skip it.

### `ModuleNotFoundError: No module named 'langchain.schema'`
```bash
pip install langchain-core langchain-text-splitters
```

### `readonly database` error in ChromaDB
```bash
rm -rf chroma_db
```
Then re-index your documents. The app now auto-recovers from this, but if you see it, a manual delete fixes it permanently.

### `torchvision` warnings in terminal
These are harmless. The `.streamlit/config.toml` file suppresses them. If they still appear, make sure the config file exists:
```bash
cat .streamlit/config.toml
```

### Gemini model not found (404)
Make sure you are using `gemini-2.5-flash` (without `preview` or date suffix). The app is pre-configured correctly.

### Scanned PDF shows "no text could be extracted"
Install OCR support (Step 6 above).

---

## Upgrading Dependencies

```bash
pip install --upgrade langchain langchain-core langchain-google-genai chromadb
```

After upgrading, restart Streamlit.

---

## Running on a Server / VM

To make the app accessible on a network:

```bash
streamlit run app.py --server.port 8501 --server.address 0.0.0.0
```

Access from other machines at `http://<your-server-ip>:8501`.

For production use, consider adding authentication via Streamlit Community Cloud or a reverse proxy (nginx).
