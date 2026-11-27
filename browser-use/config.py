"""Shared settings for the browser-use demos.

Everything comes from the environment, with the same defaults the repo
uses everywhere. The model name is never hardcoded in task code: set
OLLAMA_MODEL to swap models without touching a demo.
"""
from __future__ import annotations

import os

DEFAULT_MODEL = "qwen3-vl:8b"
FALLBACK_MODEL = "llama3.1:8b"

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL)
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
SHOP_URL = os.environ.get("SHOP_URL", "http://127.0.0.1:4322")

# Vision on by default: the agent gets a screenshot with every step.
# Set OLLAMA_VISION=0 to run text-only. No screenshot reaches the
# model then, the prompts shrink, and a text model such as qwen3:8b
# can be used instead of a vision model. Pair the two together:
# OLLAMA_MODEL=qwen3:8b OLLAMA_VISION=0
USE_VISION = os.environ.get("OLLAMA_VISION", "1").strip().lower() not in (
    "0",
    "false",
    "no",
    "off",
)
