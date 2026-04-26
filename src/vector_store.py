"""
vector_store.py
---------------
Manages the ChromaDB persistent vector store — creating, updating,
and querying the document index.

Supports two embedding providers:
  - OpenAI text-embedding-3-small  (best quality, requires OPENAI_API_KEY)
  - Local all-MiniLM-L6-v2         (free, no API key, runs on device)

OpenAI is used when the key is present; otherwise falls back to local embeddings.
"""

import os
from pathlib import Path
from typing import List, Optional

from langchain_core.documents import Document
from langchain_chroma import Chroma


# Default persist directory (relative to project root)
DEFAULT_DB_PATH = str(Path(__file__).parent.parent / "chroma_db")
COLLECTION_NAME = "document_analyzer"


def get_embeddings(openai_api_key: str = "", gemini_api_key: str = ""):
    """
    Return the best available embeddings model.

    Priority:
      1. OpenAI text-embedding-3-small  (best quality, needs OPENAI_API_KEY)
      2. Local sentence-transformers    (free, no API key, runs on device)
    """
    if openai_api_key:
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=openai_api_key,
        )
    else:
        # Multilingual local embeddings — supports German, English + 50 other languages
        from langchain_community.embeddings import FastEmbedEmbeddings
        return FastEmbedEmbeddings(model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")


def get_vector_store(
    openai_api_key: str = "",
    gemini_api_key: str = "",
    persist_directory: str = DEFAULT_DB_PATH,
) -> Chroma:
    """
    Load (or create) the ChromaDB vector store.

    Args:
        openai_api_key: OpenAI key (used if available).
        gemini_api_key: Google key (fallback when no OpenAI key).
        persist_directory: Where ChromaDB stores its files on disk.

    Returns:
        A LangChain Chroma vector store instance.
    """
    embeddings = get_embeddings(openai_api_key, gemini_api_key)
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=persist_directory,
    )


def add_documents(
    vector_store: Chroma,
    documents: List[Document],
    openai_api_key: str = "",
    gemini_api_key: str = "",
    persist_directory: str = DEFAULT_DB_PATH,
) -> List[str]:
    """
    Add a list of chunked Document objects to the vector store.
    Automatically recovers from a readonly/corrupt database by wiping and retrying once.

    Args:
        vector_store: Chroma instance to add documents to.
        documents: Chunked LangChain Document objects.
        openai_api_key: Needed for retry if DB is rebuilt.
        gemini_api_key: Needed for retry if DB is rebuilt.
        persist_directory: Path used to rebuild the DB on recovery.

    Returns:
        List of document IDs that were inserted.
    """
    try:
        return vector_store.add_documents(documents)
    except Exception as e:
        err = str(e).lower()
        if "readonly" in err or "read-only" in err or "code: 1032" in err or "locked" in err:
            # Auto-recover: wipe the corrupt DB and rebuild
            clear_vector_store(persist_directory)
            fresh_vs = get_vector_store(openai_api_key, gemini_api_key, persist_directory)
            # Update the caller's instance in-place so the session state reference stays valid
            vector_store._collection = fresh_vs._collection
            vector_store._embedding_function = fresh_vs._embedding_function
            return vector_store.add_documents(documents)
        raise


def get_retriever(
    vector_store: Chroma,
    top_k: int = 6,
):
    """
    Return a LangChain retriever that fetches top-k relevant chunks.
    Uses plain similarity search (no score threshold) so results are
    always returned regardless of the embedding model's score range.

    Args:
        vector_store: Initialized Chroma vector store.
        top_k: Number of chunks to retrieve per query.

    Returns:
        A LangChain VectorStoreRetriever.
    """
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": top_k},
    )


def clear_vector_store(persist_directory: str = DEFAULT_DB_PATH) -> None:
    """
    Delete all documents from the vector store (clears the ChromaDB directory).
    Also fixes readonly/permission issues by force-setting writable permissions first.

    Args:
        persist_directory: Path to the ChromaDB storage directory.
    """
    import shutil
    import stat

    db_path = Path(persist_directory)
    if db_path.exists():
        # Force all files to be writable before deleting (fixes readonly DB errors)
        def _force_writable(action, path, exc_info):
            os.chmod(path, stat.S_IWRITE)
            action(path)

        shutil.rmtree(db_path, onerror=_force_writable)


def get_document_count(vector_store: Chroma) -> int:
    """Return the total number of chunks stored in the vector store."""
    try:
        return vector_store._collection.count()
    except Exception:
        return 0


def get_indexed_sources(vector_store: Chroma) -> List[str]:
    """Return a deduplicated list of source filenames in the vector store."""
    try:
        results = vector_store._collection.get(include=["metadatas"])
        sources = {
            meta.get("source", "unknown")
            for meta in results.get("metadatas", [])
            if meta
        }
        return sorted(sources)
    except Exception:
        return []
