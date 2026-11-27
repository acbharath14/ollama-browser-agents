"""Ollama as the model behind browser-use 1.0.

In browser-use 1.0 the old ChatOllama was removed. The supported way to
point browser-use at Ollama is the OpenAI-compatible endpoint, exactly
like the Stagehand side does: ChatOpenAI with base_url
http://localhost:11434/v1. That endpoint is served by Ollama itself, so
nothing here talks to a hosted API and no API key exists anywhere.

The api_key value "ollama" is a dummy. Ollama's OpenAI-compatible
endpoint requires a non-empty key header and ignores its value. It is
not a real secret and must never be replaced with a real one.
"""
from __future__ import annotations

from browser_use import ChatOpenAI

from config import OLLAMA_BASE_URL, OLLAMA_MODEL


def build_llm(model: str | None = None) -> ChatOpenAI:
    """Build the chat model for an Agent. Model comes from OLLAMA_MODEL."""
    return ChatOpenAI(
        model or OLLAMA_MODEL,
        base_url=f"{OLLAMA_BASE_URL}/v1",
        api_key="ollama",
    )
