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
    assert pkg["dependencies"]["undici"] == "^8.14.0"
    assert pkg["devDependencies"]["typescript"] == "5.9.3"
    assert pkg["devDependencies"]["@types/node"] == "24.10.1"
    assert pkg["engines"]["node"] == ">=22.18.0"


def test_lockfile_matches_package_json():
    lock = json.loads((STAGEHAND / "package-lock.json").read_text(encoding="utf-8"))
    pkgs = lock["packages"]
    assert pkgs["node_modules/@browserbasehq/stagehand"]["version"] == "4.5.0"
    assert pkgs[""]["dependencies"]["@browserbasehq/stagehand"] == "4.5.0"
    assert pkgs["node_modules/undici"]["version"] == "8.14.0"
    assert pkgs[""]["dependencies"]["undici"] == "^8.14.0"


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
    # Native Ollama chat endpoint since 2026-11-28: /v1/chat/completions
    # ignores the think flag and num_ctx, so the client must not use it.
    assert "/api/chat" in text
    assert "/v1/chat/completions" not in text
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


def test_ollama_client_carries_a_long_timeout():
    # 2026-11-27: the observe call died at exactly 301s with
    # HeadersTimeoutError. Node's fetch gives up waiting for response
    # headers after 300s by default, and a thinking model on CPU takes
    # longer than that to finish before Ollama sends anything back
    # (stream:false means no headers arrive until the whole reply is
    # ready). The client must run its fetch through an undici Agent
    # with a raised timeout, fed from OLLAMA_TIMEOUT_MS (default 30
    # minutes), or the same 300s wall kills every slow call.
    client = (STAGEHAND / "src" / "ollama-client.ts").read_text(encoding="utf-8")
    assert 'from "undici"' in client
    assert "headersTimeout: timeoutMs" in client
    assert "bodyTimeout: timeoutMs" in client
    assert "dispatcher" in client
    config = (STAGEHAND / "src" / "config.ts").read_text(encoding="utf-8")
    assert "OLLAMA_TIMEOUT_MS" in config
    assert "30 * 60 * 1000" in config
    for demo in ("demo-find-price.ts", "demo-add-to-cart.ts"):
        src = (STAGEHAND / "src" / demo).read_text(encoding="utf-8")
        assert "OLLAMA_TIMEOUT_MS" in src


def test_ollama_client_uses_native_chat_with_thinking_off():
    # 2026-11-28: the observe call came back HTTP 200 after 724s with
    # an empty reply. The client had posted to /v1/chat/completions,
    # which ignores the think flag and num_ctx, so the thinking model
    # thought on every call inside the server-default 4096-token
    # window and the trace filled it before any answer was produced.
    # The native /api/chat endpoint honours both, so the client must
    # post there with think off and a 32,768-token context, ask for
    # JSON with native format, and log done_reason so the next empty
    # reply says why it stopped.
    client = (STAGEHAND / "src" / "ollama-client.ts").read_text(encoding="utf-8")
    assert "/api/chat" in client
    assert "think: false" in client
    assert "num_ctx: 32768" in client
    assert 'body.format = "json"' in client
    assert "NativeMessage" in client
    assert "images" in client
    assert "done_reason" in client


def test_stagehand_default_model_is_the_coder():
    # 2026-11-28: qwen3-vl:8b (thinking) could not finish one observe
    # call in 30 minutes; qwen2.5-coder:7b (no thinking) completed
    # demo 1 in 167s. The default is the model proven to work.
    config = (STAGEHAND / "src" / "config.ts").read_text(encoding="utf-8")
    assert '?? "qwen2.5-coder:7b"' in config


def test_demos_close_the_browser():
    # 2026-11-28: the demo printed its answer and then never exited.
    # stagehand.close() only closes the Stagehand session: it sends
    # stagehandClose to the extension and releases the browser claim
    # (a flag flip). It never closes the Chrome that localBrowser
    # launched, and the open CDP socket keeps Node alive. The demos
    # now close the browser they launched, after Stagehand.
    for name in ("demo-find-price.ts", "demo-add-to-cart.ts"):
        text = (STAGEHAND / "src" / name).read_text(encoding="utf-8")
        assert "browser.close()" in text, name
        assert text.index("stagehand.close()") < text.index("browser.close()"), name


def test_report_builder_exports():
    # The Stagehand builder mirrors browser-use/report.py: same
    # sections, same outcome words, same inline CSS. No external
    # files, no CDN, no scripts.
    text = (STAGEHAND / "src" / "report.ts").read_text(encoding="utf-8")
    assert "export function buildReportHtml" in text
    assert "export function writeReport" in text
    assert "export async function timeStep" in text
    assert "export function reportsDir" in text
    for word in ("matched", "mismatched", "error", "incomplete", "(not extracted)"):
        assert word in text, word
    assert "cdn" not in text
    assert "https://" not in text
    # The reports dir is resolved from the module file, never the cwd:
    # the demos run from stagehand/dist/.
    assert "import.meta.url" in text
    assert "process.cwd()" not in text


def test_demos_write_a_report():
    # 2026-11-28: the demos printed their answer and wrote nothing,
    # so a run could only be verified from a terminal paste. Each demo
    # now writes one HTML report in its finally block, after the
    # browser closes, and a failure to write it never fails the run.
    for name in ("demo-find-price.ts", "demo-add-to-cart.ts"):
        text = (STAGEHAND / "src" / name).read_text(encoding="utf-8")
        assert 'from "./report.js"' in text, name
        assert "timeStep(" in text, name
        assert "writeReport(" in text, name
        assert text.index("browser.close()") < text.index("writeReport("), name
        assert "could not write run report" in text, name


def test_report_builder_has_failed_verify_status():
    # A failed verification is a fourth step status, distinct from
    # "error": the run stopped at a check the demo itself ran, not at
    # a thrown exception from a timed step. The note names what was
    # expected versus what was seen.
    text = (STAGEHAND / "src" / "report.ts").read_text(encoding="utf-8")
    assert '"failed"' in text
    assert ".status-failed" in text
    assert "export async function verifyStep" in text
    assert 'kind: "verify"' in text


def test_demo_add_to_cart_verifies_login_and_cart():
    # 2026-11-28: demo 2 came back with an empty cart twice, and the
    # extract ran inside the demo's own session, so the cart was empty
    # there too. The act steps report done when the model finishes the
    # action, not when the page proves it worked, so the demo now
    # checks both steps itself before it ever extracts: the login
    # (user email in the nav) and the add (cart count 1, read from
    # the shop's own count endpoint, not the nav text, which the page
    # fills in asynchronously).
    text = (STAGEHAND / "src" / "demo-add-to-cart.ts").read_text(encoding="utf-8")
    assert "verifyStep(" in text
    assert 'data-testid="user-email"' in text
    assert '"/api/cart-count"' in text
    assert "demo@shop.test" in text
    login_act = text.index("click the Log in button")
    login_verify = text.index("user-email")
    add_act = text.index("click the Add to cart button directly")
    cart_verify = text.index("/api/cart-count")
    extract = text.index("stagehand.extract(")
    assert login_act < login_verify < add_act < cart_verify < extract


def test_demo_add_to_cart_clicks_add_button_directly():
    # 2026-11-28: the model act missed the Add to cart button three
    # times, reporting done while the cart count stayed 0, and the
    # verify run named it ("expected cart count 1 after adding, saw
    # 0"). The button is a plain form submit with a stable test id,
    # so the demo clicks it directly with Playwright instead of
    # asking the model. The submit posts to /cart/add and the shop
    # redirects to /cart, so the click waits for that navigation
    # before the cart-count check runs.
    text = (STAGEHAND / "src" / "demo-add-to-cart.ts").read_text(encoding="utf-8")
    assert "page.locator('[data-testid=\"add-to-cart\"]').click(" in text
    assert '(await page.url()).endsWith("/cart")' in text
    # 2026-11-28: the direct click landed but the page never reached
    # /cart in 10s, and the error did not say where it ended up. The
    # timeout now names the landing URL, so the next run tells us
    # which of the shop's endings it hit (/login = session lost,
    # /products = bad slug or no stock, product page = form never
    # submitted).
    assert "ended on ${landed}" in text
    assert "const landed = await page.url();" in text
    assert "page.waitForTimeout(200)" in text
    assert 'stagehand.act("click the Add to cart button")' not in text
    assert "click the Add to cart button directly" in text
    add_click = text.index("add-to-cart")
    cart_verify = text.index("/api/cart-count")
    extract = text.index("stagehand.extract(")
    assert add_click < cart_verify < extract


def test_failed_verify_step_renders_in_the_report(tmp_path):
    # Fake run data: the login act finished, the login check failed.
    # The report must show the failed verify step with its note, not
    # just an error banner.
    node_modules = STAGEHAND / "node_modules"
    if not node_modules.is_dir():
        pytest.skip("stagehand deps not installed (run: cd stagehand && npm install)")
    tsc = node_modules / ".bin" / "tsc"
    outdir = tmp_path / "report-dist"
    # Compile with the project's own tsconfig (so @types/node loads)
    # into a temp dir, not dist/.
    compiled = subprocess.run(
        [
            str(tsc),
            "-p",
            str(STAGEHAND / "tsconfig.json"),
            "--outDir",
            str(outdir),
        ],
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert compiled.returncode == 0, compiled.stdout + compiled.stderr
    script = tmp_path / "render.mjs"
    script.write_text(
        "import { buildReportHtml } from \"./report-dist/report.js\";\n"
        "const html = buildReportHtml({\n"
        "  tool: \"stagehand\",\n"
        "  demo: \"demo-add-to-cart\",\n"
        "  demoName: \"Demo 2: add a product to the cart and report the total\",\n"
        "  model: \"qwen2.5-coder:7b\",\n"
        "  startedUtc: new Date(\"2026-11-28T20:00:00Z\"),\n"
        "  finishedUtc: new Date(\"2026-11-28T20:03:36Z\"),\n"
        "  answers: [\n"
        "    { label: \"subtotal\", expected: \"$79.99\", actual: \"\" },\n"
        "    { label: \"shipping\", expected: \"$0.00\", actual: \"\" },\n"
        "    { label: \"total\", expected: \"$79.99\", actual: \"\" },\n"
        "  ],\n"
        "  outcome: \"error\",\n"
        "  steps: [\n"
        "    { kind: \"act\", instruction: \"click the Log in button\", seconds: 38.9, status: \"ok\" },\n"
        "    { kind: \"verify\", instruction: \"login took effect (user email shown in the nav)\", seconds: 0.4, status: \"failed\", note: \"expected the nav to show demo@shop.test after login, saw no user email (not logged in)\" },\n"
        "  ],\n"
        "  error: \"expected the nav to show demo@shop.test after login, saw no user email (not logged in)\",\n"
        "});\n"
        "process.stdout.write(html);\n",
        encoding="utf-8",
    )
    rendered = subprocess.run(
        ["node", str(script)], capture_output=True, text=True, timeout=60
    )
    assert rendered.returncode == 0, rendered.stderr
    html = rendered.stdout
    assert "status-failed" in html
    assert ">verify<" in html
    assert "login took effect (user email shown in the nav)" in html
    assert "saw no user email (not logged in)" in html
    assert "(not extracted)" in html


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
