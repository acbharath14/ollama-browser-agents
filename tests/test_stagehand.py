"""The Stagehand side: pinned versions, the lockfile, and the demo
scripts carrying the 4.5.0 API surface. The TypeScript itself is
checked by `tsc --noEmit` when node_modules is present."""
import json
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGEHAND = ROOT / "stagehand"


def _package():
    return json.loads((STAGEHAND / "package.json").read_text(encoding="utf-8"))


def test_stagehand_pinned_to_4_5_0():
    pkg = _package()
    assert pkg["dependencies"]["@browserbasehq/stagehand"] == "4.5.0"
    assert pkg["dependencies"]["zod"] == "4.6.6"
    assert pkg["devDependencies"]["typescript"] == "5.9.3"
    assert pkg["devDependencies"]["@types/node"] == "24.10.1"
    assert pkg["engines"]["node"] == ">=22.18.0"


def test_lockfile_matches_package_json():
    lock = json.loads((STAGEHAND / "package-lock.json").read_text(encoding="utf-8"))
    pkgs = lock["packages"]
    assert pkgs["node_modules/@browserbasehq/stagehand"]["version"] == "4.5.0"
    assert pkgs[""]["dependencies"]["@browserbasehq/stagehand"] == "4.5.0"


def test_demo_scripts_use_the_4_5_0_api():
    find_price = (STAGEHAND / "src" / "demo-find-price.ts").read_text(encoding="utf-8")
    add_to_cart = (STAGEHAND / "src" / "demo-add-to-cart.ts").read_text(encoding="utf-8")
    for text in (find_price, add_to_cart):
        assert "localBrowser.launch" in text
        assert "headless: false" in text
        assert "Stagehand.create" in text
        assert "ollamaClient" in text
        assert "stagehand.close()" in text
    assert "observe(" in find_price and "extract(" in find_price
    assert "act(" in add_to_cart and "extract(" in add_to_cart


def test_no_model_name_hardcoded_in_stagehand_demos():
    for name in ("demo-find-price.ts", "demo-add-to-cart.ts"):
        text = (STAGEHAND / "src" / name).read_text(encoding="utf-8")
        assert "qwen3-vl" not in text, name
        assert "llama3.1" not in text, name


def test_ollama_client_posts_to_localhost_only():
    text = (STAGEHAND / "src" / "ollama-client.ts").read_text(encoding="utf-8")
    assert "/v1/chat/completions" in text
    assert "localhost:11434" in text
    assert "api.openai.com" not in text
    # No credential is sent: Ollama on localhost needs no auth.
    assert "Authorization" not in text
    assert "Bearer" not in text
    config = (STAGEHAND / "src" / "config.ts").read_text(encoding="utf-8")
    assert "127.0.0.1:11434" in config


def test_demo_scripts_build_before_running():
    # node cannot run the .ts sources directly: the "./config.js" imports
    # only resolve once tsc has emitted dist/. The demo scripts compile
    # first (2026-11-27: `node src/demo-find-price.ts` died on the iMac
    # with ERR_MODULE_NOT_FOUND for src/config.js, because noEmit meant
    # no .js files existed at all).
    pkg = _package()
    assert pkg["scripts"]["build"] == "tsc"
    assert pkg["scripts"]["demo:find-price"] == "npm run build && node dist/demo-find-price.js"
    assert pkg["scripts"]["demo:add-to-cart"] == "npm run build && node dist/demo-add-to-cart.js"
    tsconfig = json.loads((STAGEHAND / "tsconfig.json").read_text(encoding="utf-8"))
    assert tsconfig["compilerOptions"]["outDir"] == "dist"


def test_tsc_no_emit_passes():
    node_modules = STAGEHAND / "node_modules"
    if not node_modules.is_dir():
        pytest.skip("stagehand deps not installed (run: cd stagehand && npm install)")
    tsc = STAGEHAND / "node_modules" / ".bin" / "tsc"
    result = subprocess.run(
        [str(tsc), "--noEmit", "-p", str(STAGEHAND / "tsconfig.json")],
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stdout + result.stderr
