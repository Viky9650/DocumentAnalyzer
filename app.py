"""
app.py
------
Document Analyzer — Agentic RAG Chat Application

Upload project documents (PDF, DOCX, XLSX, TXT, Markdown) and chat with them
using OpenAI GPT-4o or Google Gemini, fully switchable from the UI.

Run with:
    streamlit run app.py
"""

import os
import sys
import warnings
import logging
import tempfile
from pathlib import Path

# Suppress noisy third-party warnings before any imports
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
warnings.filterwarnings("ignore")
logging.getLogger("transformers").setLevel(logging.ERROR)
logging.getLogger("sentence_transformers").setLevel(logging.ERROR)

import streamlit as st
from dotenv import load_dotenv

# Add src/ to the import path
sys.path.insert(0, str(Path(__file__).parent))

from src.document_loader import load_document, chunk_documents, SUPPORTED_EXTENSIONS
from src.vector_store import (
    get_vector_store,
    add_documents,
    get_retriever,
    clear_vector_store,
    get_document_count,
    get_indexed_sources,
)
from src.llm_manager import get_llm, list_providers
from src.rag_chain import build_rag_chain, stream_answer, get_source_documents

# ── Load .env if present ─────────────────────────────────────────────────────
load_dotenv()

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Document Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Chat message styling */
    .stChatMessage { border-radius: 12px; margin-bottom: 8px; }

    /* Sidebar sections */
    .sidebar-section {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 12px;
        margin-bottom: 16px;
    }

    /* Source expander */
    .source-box {
        font-size: 0.82em;
        color: #555;
        background: #f4f4f4;
        border-left: 3px solid #4CAF50;
        padding: 8px 12px;
        border-radius: 4px;
        margin-top: 6px;
    }

    /* Status badges */
    .badge-green { color: #2e7d32; font-weight: 600; }
    .badge-orange { color: #e65100; font-weight: 600; }
</style>
""", unsafe_allow_html=True)


# ── Session state initialisation ──────────────────────────────────────────────
def init_session():
    defaults = {
        "messages": [],              # Chat history
        "vector_store": None,        # Chroma vector store instance
        "indexed_files": [],         # Filenames of indexed documents
        "openai_key": os.getenv("OPENAI_API_KEY", ""),
        "gemini_key": os.getenv("GOOGLE_API_KEY", ""),
        "selected_llm": list_providers()[0],
        "index_errors": [],          # Persist errors across reruns
        "index_success": "",         # Persist success message across reruns
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

init_session()


# ════════════════════════════════════════════════════════════════════════════
# DOCUMENT INDEXING FUNCTION  (defined before sidebar so it's in scope)
# ════════════════════════════════════════════════════════════════════════════

def _index_documents(uploaded_files):
    """Process uploaded files and add them to the ChromaDB vector store."""
    import traceback

    # Clear previous status
    st.session_state.index_errors = []
    st.session_state.index_success = ""

    progress = st.sidebar.progress(0, text="Starting indexing…")
    total = len(uploaded_files)
    all_chunks = []

    # ── Step 1: Parse documents ───────────────────────────────────────────────
    for i, uf in enumerate(uploaded_files):
        progress.progress(int((i / total) * 70), text=f"Parsing {uf.name}…")
        try:
            file_bytes = uf.getvalue()   # getvalue() is safe to call multiple times
            if not file_bytes:
                st.session_state.index_errors.append(f"⚠️ {uf.name}: file appears empty.")
                continue
            docs = load_document(uf.name, file_bytes)
            if not docs:
                st.session_state.index_errors.append(f"⚠️ {uf.name}: no text could be extracted.")
                continue
            chunks = chunk_documents(docs)
            all_chunks.extend(chunks)
        except Exception as e:
            st.session_state.index_errors.append(
                f"❌ Parsing {uf.name}:\n```\n{traceback.format_exc()}\n```"
            )

    if not all_chunks:
        progress.empty()
        st.session_state.index_errors.insert(0, "❌ No text chunks were produced. Check the errors below.")
        st.rerun()
        return

    # ── Step 2: Embed & store ─────────────────────────────────────────────────
    progress.progress(80, text="Generating embeddings…")
    try:
        vs = get_vector_store(
            openai_api_key=st.session_state.openai_key,
            gemini_api_key=st.session_state.gemini_key,
        )
        progress.progress(90, text="Storing in ChromaDB…")
        add_documents(
            vs, all_chunks,
            openai_api_key=st.session_state.openai_key,
            gemini_api_key=st.session_state.gemini_key,
        )
        st.session_state.vector_store = vs
        new_files = [uf.name for uf in uploaded_files]
        st.session_state.indexed_files = list(
            set(st.session_state.indexed_files + new_files)
        )
        st.session_state.index_success = (
            f"✅ Indexed {len(all_chunks)} chunks from {total} file(s)!"
        )
    except Exception as e:
        st.session_state.index_errors.append(
            f"❌ Embedding/storage error:\n```\n{traceback.format_exc()}\n```"
        )

    progress.progress(100, text="Done!")
    progress.empty()
    st.rerun()


# ════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/4712/4712035.png", width=60)
    st.title("Document Analyzer")
    st.caption("Chat with your project documents using AI")
    st.divider()

    # ── API Keys ─────────────────────────────────────────────────────────────
    with st.expander("🔑 API Keys", expanded=not (st.session_state.openai_key or st.session_state.gemini_key)):
        openai_key = st.text_input(
            "OpenAI API Key",
            value=st.session_state.openai_key,
            type="password",
            placeholder="sk-...",
            help="Required for GPT-4o and for generating embeddings",
        )
        gemini_key = st.text_input(
            "Google Gemini API Key",
            value=st.session_state.gemini_key,
            type="password",
            placeholder="AIza...",
            help="Required for Gemini 1.5 Pro / Flash",
        )
        if st.button("💾 Save Keys", use_container_width=True):
            st.session_state.openai_key = openai_key
            st.session_state.gemini_key = gemini_key
            # Reset vector store so it picks up the new key
            st.session_state.vector_store = None
            st.success("Keys saved!")

    st.divider()

    # ── LLM Selector ─────────────────────────────────────────────────────────
    st.subheader("🤖 LLM Model")
    selected_llm = st.selectbox(
        "Choose AI model",
        options=list_providers(),
        index=list_providers().index(st.session_state.selected_llm),
        help="Switch between OpenAI and Gemini at any time",
        label_visibility="collapsed",
    )
    st.session_state.selected_llm = selected_llm

    # Show which keys are needed
    if "GPT" in selected_llm:
        if st.session_state.openai_key:
            st.markdown('<span class="badge-green">✓ OpenAI key set</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="badge-orange">⚠ OpenAI key required</span>', unsafe_allow_html=True)
    else:
        if st.session_state.gemini_key:
            st.markdown('<span class="badge-green">✓ Gemini key set</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="badge-orange">⚠ Gemini key required</span>', unsafe_allow_html=True)
    if st.session_state.openai_key:
        st.markdown('<span class="badge-green">✓ Using OpenAI embeddings</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="badge-green">✓ Using local embeddings (free)</span>', unsafe_allow_html=True)

    st.divider()

    # ── Document Upload ───────────────────────────────────────────────────────
    st.subheader("📁 Upload Documents")
    uploaded_files = st.file_uploader(
        "Upload project documents",
        type=[ext.lstrip(".") for ext in SUPPORTED_EXTENSIONS],
        accept_multiple_files=True,
        label_visibility="collapsed",
        help="Supports PDF, DOCX, XLSX, TXT, Markdown",
    )

    if uploaded_files:
        if st.button("⚡ Index Documents", type="primary", use_container_width=True):
            if not st.session_state.openai_key and not st.session_state.gemini_key:
                st.session_state.index_errors = ["❌ An OpenAI or Google Gemini API key is required for embedding."]
                st.rerun()
            else:
                _index_documents(uploaded_files)

    # Show persistent status messages (survive rerun)
    if st.session_state.get("index_success"):
        st.success(st.session_state.index_success)
    for err in st.session_state.get("index_errors", []):
        st.error(err)

    st.divider()

    # ── Indexed documents status ──────────────────────────────────────────────
    st.subheader("📚 Indexed Documents")
    if st.session_state.vector_store:
        sources = get_indexed_sources(st.session_state.vector_store)
        count = get_document_count(st.session_state.vector_store)
        st.caption(f"**{count}** chunks from **{len(sources)}** file(s)")
        for src in sources:
            st.markdown(f"• `{src}`")
    else:
        st.caption("No documents indexed yet.")

    if st.button("🗑️ Clear Index", use_container_width=True):
        clear_vector_store()
        st.session_state.vector_store = None
        st.session_state.indexed_files = []
        st.success("Index cleared.")

    st.divider()

    # ── Chat controls ─────────────────────────────────────────────────────────
    if st.button("🔄 Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.caption("Built with LangChain · ChromaDB · Streamlit")


# ════════════════════════════════════════════════════════════════════════════
# MAIN CHAT AREA
# ════════════════════════════════════════════════════════════════════════════

st.markdown("## 💬 Chat with Your Documents")

# ── Welcome / empty state ─────────────────────────────────────────────────────
if not st.session_state.messages:
    if not st.session_state.vector_store or get_document_count(st.session_state.vector_store) == 0:
        st.info(
            "**👈 Get started in 3 steps:**\n\n"
            "1. Enter your API keys in the sidebar\n"
            "2. Upload your project documents\n"
            "3. Click **Index Documents**, then start chatting!",
            icon="📄",
        )
    else:
        st.info(
            "Documents are indexed and ready! Ask me anything about them.",
            icon="✅",
        )

# ── Render chat history ───────────────────────────────────────────────────────
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        # Show source citations if stored
        if msg.get("sources"):
            with st.expander("📎 Source chunks used", expanded=False):
                for src_doc in msg["sources"]:
                    meta = src_doc.metadata
                    source = meta.get("source", "unknown")
                    page = meta.get("page", meta.get("sheet", ""))
                    location = f" · page {page}" if page else ""
                    st.markdown(
                        f'<div class="source-box">'
                        f'<strong>{source}{location}</strong><br>{src_doc.page_content[:400]}…'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

# ── Chat input ────────────────────────────────────────────────────────────────
if prompt := st.chat_input("Ask a question in English or German / Fragen Sie auf Englisch oder Deutsch…"):

    # Validate preconditions
    if not st.session_state.vector_store or get_document_count(st.session_state.vector_store) == 0:
        st.warning("Please upload and index documents first.")
        st.stop()

    needs_gemini = "Gemini" in st.session_state.selected_llm
    has_embed_key = st.session_state.openai_key or st.session_state.gemini_key

    if not has_embed_key:
        st.error("An OpenAI or Google Gemini API key is required for embeddings.")
        st.stop()

    if "GPT" in st.session_state.selected_llm and not st.session_state.openai_key:
        st.error("OpenAI API key is required for GPT-4o.")
        st.stop()

    if needs_gemini and not st.session_state.gemini_key:
        st.error("Google Gemini API key is required for the selected model.")
        st.stop()

    # Store and display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate and stream assistant response
    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        try:
            # Build retriever and LLM
            retriever = get_retriever(st.session_state.vector_store, top_k=6)
            llm = get_llm(
                provider=st.session_state.selected_llm,
                openai_api_key=st.session_state.openai_key,
                gemini_api_key=st.session_state.gemini_key,
            )
            chain = build_rag_chain(retriever, llm)

            # Stream tokens
            for token in stream_answer(chain, prompt):
                full_response += token
                response_placeholder.markdown(full_response + "▌")

            response_placeholder.markdown(full_response)

            # Retrieve sources for citation display
            source_docs = get_source_documents(retriever, prompt)

        except Exception as e:
            full_response = f"⚠️ Error generating response: {str(e)}"
            response_placeholder.error(full_response)
            source_docs = []

        # Show source citations inline
        if source_docs:
            with st.expander("📎 Source chunks used", expanded=False):
                for src_doc in source_docs:
                    meta = src_doc.metadata
                    source = meta.get("source", "unknown")
                    page = meta.get("page", meta.get("sheet", ""))
                    location = f" · page {page}" if page else ""
                    st.markdown(
                        f'<div class="source-box">'
                        f'<strong>{source}{location}</strong><br>{src_doc.page_content[:400]}…'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

        # Save to history
        st.session_state.messages.append({
            "role": "assistant",
            "content": full_response,
            "sources": source_docs,
        })

# ── Suggested questions (shown when docs are indexed) ─────────────────────────
if (
    st.session_state.vector_store
    and get_document_count(st.session_state.vector_store) > 0
    and not st.session_state.messages
):
    st.markdown("**💡 Try asking:**")
    suggestions = [
        "Summarize the main objectives",
        "Fasse die wichtigsten Punkte zusammen",
        "What are the key risks mentioned?",
        "Welche Entscheidungen wurden getroffen?",
        "Answer in both German and English",
    ]
    cols = st.columns(len(suggestions))
    for col, suggestion in zip(cols, suggestions):
        with col:
            if st.button(suggestion, use_container_width=True):
                st.session_state.messages.append({"role": "user", "content": suggestion})
                st.rerun()
