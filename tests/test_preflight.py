"""Preflight checks: version parsing, Chrome detection, and the Ollama
reachability check, all with the network and the filesystem mocked."""
import io
import json
import urllib.error

import preflight


def test_version_tuple():
    assert preflight._version_tuple("v24.22.1") == (24, 22, 1)
    assert preflight._version_tuple("22.18.0") == (22, 18, 0)
    assert preflight._version_tuple("v22.18") == (22, 18)


def test_node_too_old_is_a_problem(monkeypatch):
    monkeypatch.setattr(preflight.shutil, "which", lambda name: "/usr/bin/node")
    monkeypatch.setattr(
        preflight.subprocess,
        "run",
        lambda *a, **k: type("R", (), {"stdout": "v20.10.0"})(),
    )
    problems, notes = [], []
    preflight.check_node(problems, notes)
    assert len(problems) == 1 and "22.18" in problems[0]


def test_node_new_enough_is_a_note(monkeypatch):
    monkeypatch.setattr(preflight.shutil, "which", lambda name: "/usr/bin/node")
    monkeypatch.setattr(
        preflight.subprocess,
        "run",
        lambda *a, **k: type("R", (), {"stdout": "v24.22.1"})(),
    )
    problems, notes = [], []
    preflight.check_node(problems, notes)
    assert problems == [] and len(notes) == 1


def _fake_tags_response(models):
    body = json.dumps({"models": [{"name": name} for name in models]}).encode()

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    return Resp(body)


def test_ollama_down_is_a_problem(monkeypatch):
    def _raise(*a, **k):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(preflight.urllib.request, "urlopen", _raise)
    problems, notes = [], []
    preflight.check_ollama(problems, notes)
    assert len(problems) == 1 and "ollama serve" in problems[0]


def test_ollama_up_model_pulled_is_a_note(monkeypatch):
    monkeypatch.setattr(
        preflight.urllib.request,
        "urlopen",
        lambda *a, **k: _fake_tags_response(["qwen3-coder:30b", "llama3.1:8b"]),
    )
    problems, notes = [], []
    preflight.check_ollama(problems, notes)
    assert problems == [] and "pulled" in notes[0]


def test_ollama_up_model_missing_is_a_problem(monkeypatch):
    monkeypatch.setattr(
        preflight.urllib.request,
        "urlopen",
        lambda *a, **k: _fake_tags_response(["llama3.1:8b"]),
    )
    problems, notes = [], []
    preflight.check_ollama(problems, notes)
    assert len(problems) == 1 and "ollama pull qwen3-coder:30b" in problems[0]


def test_find_chrome_prefers_the_env_override(monkeypatch, tmp_path):
    fake = tmp_path / "Google Chrome"
    fake.write_text("fake")
    monkeypatch.setenv("CHROME_PATH", str(fake))
    assert preflight.find_chrome() == str(fake)


def test_find_chrome_returns_none_when_nothing_found(monkeypatch):
    monkeypatch.delenv("CHROME_PATH", raising=False)
    monkeypatch.setattr(preflight.shutil, "which", lambda name: None)
    monkeypatch.setattr(preflight.Path, "exists", lambda self: False)
    assert preflight.find_chrome() is None
