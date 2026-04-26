"""
llm_manager.py
--------------
Factory for creating OpenAI and Google Gemini LLM instances
compatible with LangChain's chat interface.
"""

from typing import Literal

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI


LLMProvider = Literal[
    "Google Gemini 2.5 Flash",
    "Google Gemini 2.0 Flash",
    "Google Gemini 1.5 Pro",
    "Google Gemini 1.5 Flash",
    "OpenAI GPT-4o",
]

# Map display names → model identifiers
MODEL_MAP = {
    "Google Gemini 2.5 Flash": {
        "provider": "gemini",
        "model_id": "gemini-2.5-flash",
    },
    "Google Gemini 2.0 Flash": {
        "provider": "gemini",
        "model_id": "gemini-2.0-flash",
    },
    "Google Gemini 1.5 Pro": {
        "provider": "gemini",
        "model_id": "gemini-1.5-pro",
    },
    "Google Gemini 1.5 Flash": {
        "provider": "gemini",
        "model_id": "gemini-1.5-flash",
    },
    "OpenAI GPT-4o": {
        "provider": "openai",
        "model_id": "gpt-4o",
    },
}


def get_llm(
    provider: LLMProvider,
    openai_api_key: str = "",
    gemini_api_key: str = "",
    temperature: float = 0.2,
    streaming: bool = True,
):
    """
    Return a LangChain-compatible chat LLM for the requested provider.

    Args:
        provider: One of the keys in MODEL_MAP.
        openai_api_key: Required when provider is OpenAI.
        gemini_api_key: Required when provider is Gemini.
        temperature: Sampling temperature (lower = more deterministic).
        streaming: Whether to stream tokens back to the caller.

    Returns:
        A LangChain BaseChatModel instance.

    Raises:
        ValueError: If the required API key is missing.
    """
    config = MODEL_MAP.get(provider)
    if config is None:
        raise ValueError(f"Unknown provider '{provider}'. Choose from: {list(MODEL_MAP)}")

    if config["provider"] == "openai":
        if not openai_api_key:
            raise ValueError("OpenAI API key is required for GPT-4o.")
        return ChatOpenAI(
            model=config["model_id"],
            openai_api_key=openai_api_key,
            temperature=temperature,
            streaming=streaming,
        )

    elif config["provider"] == "gemini":
        if not gemini_api_key:
            raise ValueError("Google API key is required for Gemini models.")
        return ChatGoogleGenerativeAI(
            model=config["model_id"],
            google_api_key=gemini_api_key,
            temperature=temperature,
            streaming=streaming,
            convert_system_message_to_human=True,
        )


def list_providers() -> list[str]:
    """Return all available LLM provider display names."""
    return list(MODEL_MAP.keys())
