"""Shared settings for the browser-use demos.

Everything comes from the environment, with the same defaults the repo
uses everywhere. The model name is never hardcoded in task code: set
OLLAMA_MODEL to swap models without touching a demo.
"""
from __future__ import annotations

import os

DEFAULT_MODEL = "qwen3-coder:30b"
FALLBACK_MODEL = "llama3.1:8b"

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
SHOP_URL = os.environ.get("SHOP_URL", "http://127.0.0.1:4322")

# Vision off by default: the default model is text-only, and sending
# it screenshots fails (the judge rejects the request, as seen Nov 27
# when a screenshot reached a text-only model). Set OLLAMA_VISION=1
# with a vision model to turn screenshots back on:
# OLLAMA_MODEL=qwen3-vl:8b OLLAMA_VISION=1
USE_VISION = os.environ.get("OLLAMA_VISION", "0").strip().lower() not in (
    "0",
    "false",
    "no",
    "off",
)
