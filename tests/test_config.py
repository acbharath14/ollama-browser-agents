"""Env and config handling: the model comes from OLLAMA_MODEL, never
from a hardcoded name in task code."""
import importlib
import os
import pathlib

import config


def _reload_config(monkeypatch, env):
    for key in ("OLLAMA_MODEL", "OLLAMA_BASE_URL", "SHOP_URL", "OLLAMA_VISION"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("OLLAMA_MODEL", env.get("OLLAMA_MODEL", "qwen3-vl:8b"))
    if "OLLAMA_BASE_URL" in env:
        monkeypatch.setenv("OLLAMA_BASE_URL", env["OLLAMA_BASE_URL"])
    if "SHOP_URL" in env:
        monkeypatch.setenv("SHOP_URL", env["SHOP_URL"])
    if "OLLAMA_VISION" in env:
        monkeypatch.setenv("OLLAMA_VISION", env["OLLAMA_VISION"])
    return importlib.reload(config)


def test_default_model_is_qwen3_vl(monkeypatch):
    cfg = _reload_config(monkeypatch, {})
    assert cfg.OLLAMA_MODEL == "qwen3-vl:8b"
    assert cfg.OLLAMA_BASE_URL == "http://127.0.0.1:11434"
    assert cfg.SHOP_URL == "http://127.0.0.1:4322"


def test_model_override_is_respected(monkeypatch):
    cfg = _reload_config(monkeypatch, {"OLLAMA_MODEL": "llama3.1:8b"})
    assert cfg.OLLAMA_MODEL == "llama3.1:8b"


def test_vision_is_on_by_default(monkeypatch):
    cfg = _reload_config(monkeypatch, {})
    assert cfg.USE_VISION is True


def test_vision_off_with_zero(monkeypatch):
    cfg = _reload_config(monkeypatch, {"OLLAMA_VISION": "0"})
    assert cfg.USE_VISION is False


def test_vision_off_with_false(monkeypatch):
    cfg = _reload_config(monkeypatch, {"OLLAMA_VISION": "false"})
    assert cfg.USE_VISION is False


def test_vision_on_with_one(monkeypatch):
    cfg = _reload_config(monkeypatch, {"OLLAMA_VISION": "1"})
    assert cfg.USE_VISION is True


def test_no_model_name_hardcoded_in_demo_tasks():
    root = pathlib.Path(__file__).resolve().parent.parent
    for name in ("demo_find_price.py", "demo_add_to_cart.py"):
        text = (root / "browser-use" / name).read_text(encoding="utf-8")
        assert "qwen3-vl" not in text, name
        assert "llama3.1" not in text, name


def test_build_llm_points_at_local_ollama(monkeypatch):
    import ollama_llm

    monkeypatch.setenv("OLLAMA_MODEL", "qwen3-vl:8b")
    importlib.reload(config)
    importlib.reload(ollama_llm)
    llm = ollama_llm.build_llm()
    assert llm.model == "qwen3-vl:8b"
    assert llm.base_url == "http://127.0.0.1:11434/v1"


def test_build_llm_accepts_an_explicit_model(monkeypatch):
    import ollama_llm

    llm = ollama_llm.build_llm("llama3.1:8b")
    assert llm.model == "llama3.1:8b"
