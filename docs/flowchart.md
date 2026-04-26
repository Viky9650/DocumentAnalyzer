# Document Analyzer — System Flowchart

## Full System Architecture

```mermaid
flowchart TD
    subgraph INPUT["📥 Input Layer"]
        U([👤 User]) --> UP[Upload Documents]
        UP --> FT{File Type?}
        FT -->|PDF| PDF[pypdf Parser\nOCR Fallback]
        FT -->|DOCX| DOCX[python-docx\nParser]
        FT -->|XLSX| XLSX[pandas\nParser]
        FT -->|TXT/MD| TXT[Plain Text\nReader]
    end

    subgraph INDEX["⚙️ Indexing Pipeline"]
        PDF & DOCX & XLSX & TXT --> CHUNK[Text Chunker\nRecursiveCharacterTextSplitter\n1000 chars · 150 overlap]
        CHUNK --> EMB{Embedding\nProvider}
        EMB -->|OpenAI key set| OAI[OpenAI\ntext-embedding-3-small]
        EMB -->|Gemini only| HF[HuggingFace\nparaphrase-multilingual-MiniLM]
        OAI & HF --> CHROMA[(ChromaDB\nPersistent Vector Store)]
    end

    subgraph QUERY["💬 Query Pipeline"]
        Q([👤 Question\nDE / EN]) --> QEMB[Embed Query\nsame model as index]
        QEMB --> RET[Retriever\nTop-6 similar chunks]
        CHROMA --> RET
        RET --> PROMPT[Prompt Builder\nContext + Question]
        PROMPT --> LLM{LLM\nSelector}
        LLM -->|GPT| GPT[OpenAI GPT-4o]
        LLM -->|Gemini 2.5 Flash| GEM[Google Gemini\n2.5 Flash]
        LLM -->|Gemini 2.0 Flash| GEM2[Google Gemini\n2.0 Flash]
        LLM -->|Gemini 1.5| GEM3[Google Gemini\n1.5 Pro/Flash]
        GPT & GEM & GEM2 & GEM3 --> STREAM[Streamed Response\n🇩🇪 Deutsch + 🇬🇧 English]
        STREAM --> CITE[Source Citations\nDoc · Page]
    end

    subgraph UI["🖥️ Streamlit UI"]
        STREAM --> CHAT[Chat Interface]
        CITE --> CHAT
        CHAT --> U
    end

    INPUT --> INDEX
    INDEX --> QUERY
```

---

## Indexing Flow (Step-by-Step)

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant DL as Document Loader
    participant CS as Text Chunker
    participant EMB as Embeddings
    participant DB as ChromaDB

    User->>UI: Upload file(s)
    User->>UI: Click ⚡ Index Documents
    UI->>DL: Pass file bytes + filename
    DL->>DL: Detect extension
    alt PDF (text-based)
        DL->>DL: pypdf text extraction
    else PDF (scanned)
        DL->>DL: pdf2image + pytesseract OCR
    else DOCX
        DL->>DL: python-docx paragraphs + tables
    else XLSX
        DL->>DL: pandas sheet-by-sheet
    else TXT/MD
        DL->>DL: plain read
    end
    DL->>CS: Raw Document objects
    CS->>CS: Split into 1000-char chunks (150 overlap)
    CS->>EMB: List of text chunks
    EMB->>EMB: Generate vectors
    EMB->>DB: Upsert chunks + metadata
    DB-->>UI: ✅ Indexed N chunks from M file(s)
    UI-->>User: Success message
```

---

## Query Flow (Step-by-Step)

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit UI
    participant EMB as Embeddings
    participant DB as ChromaDB
    participant RAG as RAG Chain
    participant LLM as LLM (GPT-4o / Gemini)

    User->>UI: Ask question (DE or EN)
    UI->>EMB: Embed question
    EMB->>DB: Similarity search (top-6)
    DB-->>RAG: Retrieved chunks + metadata
    RAG->>RAG: Build prompt with context
    RAG->>LLM: Send prompt
    LLM-->>UI: Stream tokens
    UI-->>User: 🇩🇪 Deutsch answer
    UI-->>User: 🇬🇧 English answer
    UI-->>User: 📎 Source citations (doc + page)
```

---

## Error Recovery Flow

```mermaid
flowchart TD
    ADD[add_documents called] --> TRY{Try upsert}
    TRY -->|Success| DONE[✅ Indexed]
    TRY -->|readonly / locked error| DETECT[Detect DB corruption]
    DETECT --> WIPE[Force-chmod + rm chroma_db]
    WIPE --> REBUILD[Recreate fresh ChromaDB]
    REBUILD --> RETRY[Retry upsert]
    RETRY --> DONE
```
