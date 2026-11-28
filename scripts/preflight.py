"""Preflight: check the setup this repo needs, and install what is missing.

What it checks:
  Python 3.11+, Node 22.18+, Ollama reachable with the OLLAMA_MODEL
  model pulled, a Chrome/Chromium for the two tools, and the ShopDemo
  server (as a note only, since it may simply not be running yet).

What it installs (only with --install, which the test runner uses):
  the Python deps from browser-use/requirements.lock and the Node deps
  with `npm ci` in stagehand/. Only what is missing is installed.

What it never installs: browsers, Ollama, models, or ShopDemo. For
those it prints the exact fix command and exits non-zero.

Usage:
  python scripts/preflight.py [--install]
  SKIP_PREFLIGHT=1 ./run_tests.sh   (skip preflight in the test runner)
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3-coder:30b")
SHOP_URL = os.environ.get("SHOP_URL", "http://127.0.0.1:4322")


def _version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(p) for p in text.strip().lstrip("v").split(".") if p.isdigit())


def check_python(problems: list[str], notes: list[str]) -> None:
    if sys.version_info >= (3, 11):
        notes.append(f"Python {sys.version.split()[0]}")
    else:
        problems.append(
            f"Python {sys.version.split()[0]} < 3.11: install Python 3.11 or newer"
        )


def check_node(problems: list[str], notes: list[str]) -> None:
    node = shutil.which("node")
    if not node:
        problems.append("Node not found: install Node 22.18 or newer")
        return
    try:
        out = subprocess.run(
            [node, "--version"], capture_output=True, text=True, timeout=30
        ).stdout
    except Exception as e:  # noqa: BLE001 - report, do not crash
        problems.append(f"could not run node --version: {e}")
        return
    if _version_tuple(out) >= (22, 18):
        notes.append(f"Node {out.strip()}")
    else:
        problems.append(f"Node {out.strip()} < 22.18: install Node 22.18 or newer")


def check_ollama(problems: list[str], notes: list[str]) -> None:
    try:
        with urllib.request.urlopen(
            f"{OLLAMA_BASE_URL}/api/tags", timeout=5
        ) as resp:
            tags = json.loads(resp.read())
    except Exception:  # noqa: BLE001 - Ollama down is a setup gap, not a crash
        problems.append(
            f"Ollama not reachable at {OLLAMA_BASE_URL}: start it with: ollama serve"
        )
        return
    names = [m.get("name", "") for m in tags.get("models", [])]
    if any(n == OLLAMA_MODEL or n.startswith(OLLAMA_MODEL + ":") for n in names):
        notes.append(f"Ollama model {OLLAMA_MODEL}: pulled")
    else:
        problems.append(
            f"Ollama model {OLLAMA_MODEL} is not pulled: run: ollama pull {OLLAMA_MODEL}"
        )


def check_python_deps(problems: list[str], notes: list[str], install: bool) -> None:
    try:
        import browser_use  # noqa: F401
    except ImportError:
        if install:
            print("installing browser-use from the lockfile ...")
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip",
                    "install",
                    "-r",
                    str(ROOT / "browser-use" / "requirements.lock"),
                ]
            )
            if result.returncode == 0:
                return check_python_deps(problems, notes, install=False)
        problems.append(
            "browser-use not installed: run: python -m pip install -r browser-use/requirements.txt"
        )
        return
    notes.append("browser-use: installed")


def check_node_deps(problems: list[str], notes: list[str], install: bool) -> None:
    stagehand = ROOT / "stagehand" / "node_modules" / "@browserbasehq" / "stagehand"
    if stagehand.is_dir():
        notes.append("stagehand: installed")
        return
    if install:
        print("installing stagehand deps with npm ci ...")
        result = subprocess.run(["npm", "ci"], cwd=str(ROOT / "stagehand"))
        if result.returncode == 0:
            return check_node_deps(problems, notes, install=False)
    problems.append(
        "stagehand deps not installed: run: cd stagehand && npm install"
    )


def find_chrome() -> str | None:
    override = os.environ.get("CHROME_PATH")
    if override and Path(override).exists():
        return override
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def check_browsers(problems: list[str], notes: list[str]) -> None:
    chrome = find_chrome()
    if chrome:
        notes.append(f"Chrome: {chrome}")
    else:
        problems.append(
            "No Chrome found (Stagehand needs a real Chrome): install Google Chrome"
        )
    cache_roots = [
        Path.home() / "Library" / "Caches" / "ms-playwright",
        Path.home() / ".cache" / "ms-playwright",
    ]
    chromium = any(
        root.is_dir() and any(p.name.startswith("chromium-") for p in root.iterdir())
        for root in cache_roots
    )
    if chromium:
        notes.append("browser-use Chromium: present in the Playwright cache")
    else:
        problems.append(
            "No Chromium for browser-use: run: browser-use install "
            "(needs uv) or: pip install playwright && playwright install chromium"
        )


def check_shop(notes: list[str]) -> None:
    try:
        with urllib.request.urlopen(SHOP_URL, timeout=3) as resp:
            resp.read(1)
        notes.append(f"ShopDemo: responding at {SHOP_URL}")
    except Exception:  # noqa: BLE001 - the shop may simply not be running yet
        notes.append(
            "ShopDemo: not responding (start it when you run a demo): "
            "cd ~/Documents/ai-playwright-framework && npm run serve:shop"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--install",
        action="store_true",
        help="install missing pip/npm deps (never browsers, Ollama, or models)",
    )
    args = parser.parse_args()
    problems: list[str] = []
    notes: list[str] = []
    check_python(problems, notes)
    check_node(problems, notes)
    check_ollama(problems, notes)
    check_python_deps(problems, notes, args.install)
    check_node_deps(problems, notes, args.install)
    check_browsers(problems, notes)
    check_shop(notes)
    for note in notes:
        print(f"  ok: {note}")
    for problem in problems:
        print(f"  PROBLEM: {problem}")
    if problems:
        print(f"preflight: {len(problems)} problem(s), see the fix commands above")
        return 1
    print("preflight: all checks pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
