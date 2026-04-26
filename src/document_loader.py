"""
document_loader.py
------------------
Handles loading and parsing of PDF, DOCX, XLSX, TXT and Markdown files
into LangChain Document objects ready for chunking and embedding.
"""

import os
import io
import pandas as pd
from pathlib import Path
from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


# ── Supported extensions ────────────────────────────────────────────────────
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".xls", ".txt", ".md"}


def load_document(file_path: str | Path, file_bytes: bytes = None) -> List[Document]:
    """
    Load a single document from a file path or raw bytes.

    Args:
        file_path: Path to the file (used to detect extension and set metadata).
        file_bytes: Raw bytes of the file (used when loading from Streamlit upload).

    Returns:
        List of LangChain Document objects (one per page/sheet where applicable).
    """
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. "
            f"Supported: {', '.join(SUPPORTED_EXTENSIONS)}"
        )

    source = str(path.name)

    if ext == ".pdf":
        return _load_pdf(file_bytes or path, source)
    elif ext == ".docx":
        return _load_docx(file_bytes or path, source)
    elif ext in {".xlsx", ".xls"}:
        return _load_xlsx(file_bytes or path, source)
    elif ext in {".txt", ".md"}:
        return _load_text(file_bytes or path, source)


# ── PDF ─────────────────────────────────────────────────────────────────────

def _load_pdf(source, filename: str) -> List[Document]:
    from pypdf import PdfReader

    pdf_bytes = source if isinstance(source, bytes) else Path(source).read_bytes()
    reader = PdfReader(io.BytesIO(pdf_bytes))

    docs = []
    pages_needing_ocr = []

    # First pass: normal text extraction
    for i, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if text:
            docs.append(Document(
                page_content=text,
                metadata={"source": filename, "page": i + 1, "type": "pdf"}
            ))
        else:
            pages_needing_ocr.append(i)

    # Second pass: OCR for pages with no extractable text
    if pages_needing_ocr:
        ocr_docs = _ocr_pdf_pages(pdf_bytes, filename, pages_needing_ocr)
        docs.extend(ocr_docs)

    # Sort by page number
    docs.sort(key=lambda d: d.metadata.get("page", 0))
    return docs


def _ocr_pdf_pages(pdf_bytes: bytes, filename: str, page_indices: list) -> List[Document]:
    """
    Run OCR on specific pages of a PDF using pdf2image + pytesseract.
    Falls back gracefully if either library is not installed.
    """
    try:
        import pytesseract
        from pdf2image import convert_from_bytes
    except ImportError:
        raise ImportError(
            "This PDF appears to be scanned (image-based). "
            "To read it, install OCR support:\n"
            "  brew install tesseract poppler\n"
            "  pip install pytesseract pdf2image"
        )

    docs = []
    # Convert only the pages that need OCR (1-indexed for pdf2image)
    first_page = min(page_indices) + 1
    last_page  = max(page_indices) + 1

    images = convert_from_bytes(
        pdf_bytes,
        first_page=first_page,
        last_page=last_page,
        dpi=200,
    )

    for img, page_idx in zip(images, page_indices):
        text = pytesseract.image_to_string(img).strip()
        if text:
            docs.append(Document(
                page_content=text,
                metadata={"source": filename, "page": page_idx + 1, "type": "pdf-ocr"}
            ))

    return docs


# ── DOCX ────────────────────────────────────────────────────────────────────

def _load_docx(source, filename: str) -> List[Document]:
    import docx

    if isinstance(source, bytes):
        doc = docx.Document(io.BytesIO(source))
    else:
        doc = docx.Document(str(source))

    full_text = []

    # Extract paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            full_text.append(para.text.strip())

    # Extract tables
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(
                cell.text.strip() for cell in row.cells if cell.text.strip()
            )
            if row_text:
                full_text.append(row_text)

    text = "\n".join(full_text)
    return [Document(
        page_content=text,
        metadata={"source": filename, "page": 1, "type": "docx"}
    )]


# ── XLSX ────────────────────────────────────────────────────────────────────

def _load_xlsx(source, filename: str) -> List[Document]:
    if isinstance(source, bytes):
        xls = pd.ExcelFile(io.BytesIO(source))
    else:
        xls = pd.ExcelFile(str(source))

    docs = []
    for sheet_name in xls.sheet_names:
        df = xls.parse(sheet_name)
        df = df.dropna(how="all").fillna("")

        # Convert to readable text representation
        text = f"Sheet: {sheet_name}\n"
        text += df.to_string(index=False)

        if text.strip():
            docs.append(Document(
                page_content=text,
                metadata={"source": filename, "sheet": sheet_name, "type": "xlsx"}
            ))
    return docs


# ── TXT / Markdown ──────────────────────────────────────────────────────────

def _load_text(source, filename: str) -> List[Document]:
    if isinstance(source, bytes):
        text = source.decode("utf-8", errors="replace")
    else:
        text = Path(source).read_text(encoding="utf-8", errors="replace")

    ext = Path(filename).suffix.lower()
    doc_type = "markdown" if ext == ".md" else "text"

    return [Document(
        page_content=text.strip(),
        metadata={"source": filename, "page": 1, "type": doc_type}
    )]


# ── Text Splitter ────────────────────────────────────────────────────────────

def chunk_documents(
    documents: List[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> List[Document]:
    """
    Split documents into smaller chunks suitable for embedding.

    Args:
        documents: List of LangChain Document objects.
        chunk_size: Max characters per chunk.
        chunk_overlap: Overlap between consecutive chunks.

    Returns:
        List of chunked Document objects.
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(documents)
