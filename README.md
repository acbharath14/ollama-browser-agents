# ollama-browser-agents

Two browser-automation tools, each driving the same local shop with the
same local model. One repo, two demos, no hosted anything.

browser-use (Python) and Stagehand (TypeScript) both automate a real
browser. Here each one runs two small jobs against ShopDemo, a local
store app from the ai-playwright-framework repo: find a product and
report its price, then log in, add that product to the cart, and report
the cart total. The model behind both is Ollama on localhost, so
nothing leaves the machine and there is no API key anywhere in this
repo.

## What it proves

That a local 8B vision model can drive a browser through either tool
on a real page, with the model, the browser, and the shop all running
on the same Mac. That is the whole point of the repo.

## What it does not prove

A local 8B model on CPU is slower and less reliable than a hosted
model on multi-step tasks. If a demo misreads a page or loops, that is
the model, not necessarily the tool. Live result, Nov 27 on the 2017
iMac: the browser-use vision demos never completed one step. Demo 1
hit five 300-second per-request timeouts and the 1700-second overall
cap, 0 steps in 1704 seconds. Every step sends a screenshot to the
vision model, and on this CPU the model cannot finish one response
inside 300 seconds. The text-only retry below is unproven. Stagehand vision through Ollama's
OpenAI-compatible endpoint is unproven: the screenshots reach the
model, but no one has measured whether it answers Stagehand's
questions from them yet. Stagehand cannot run headless, so its browser
window stays visible. And nothing here compares the two tools: there
is no scoring, no winner, just each tool doing its own happy path.

## Setup (iMac)

Clone the repo, then work from its folder:

```
git clone https://github.com/acbharath14/ollama-browser-agents.git
cd ollama-browser-agents
python3 -m venv .venv
.venv/bin/python -m pip install -r browser-use/requirements.txt
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
cd stagehand
npm install
cd ..
```

Start Ollama and pull the models (first time only). Stagehand
defaults to qwen2.5-coder:7b, browser-use to qwen3-coder:30b:

```
ollama pull qwen2.5-coder:7b
ollama pull qwen3-coder:30b
```

If Ollama already runs at login through the macOS app, it already
holds port 11434. Running `ollama serve` again then fails with
address already in use. Skip it and pull directly against the
running server.

Start ShopDemo in a second terminal:

```
cd ~/Documents/ai-playwright-framework
npm run serve:shop
```

Stagehand needs Google Chrome installed. browser-use uses its own
Chromium, installed above. If everything is in place, the preflight
script says so:

```
.venv/bin/python scripts/preflight.py
```

It prints a fix command for anything missing. It never installs a
browser or a model itself.

## Run the demos

browser-use:

```
.venv/bin/python browser-use/demo_find_price.py
.venv/bin/python browser-use/demo_add_to_cart.py
```

Stagehand (from the stagehand folder: there is no package.json at the repo root):

```
cd stagehand
npm run demo:find-price
npm run demo:add-to-cart
cd ..
```

Each demo prints its answer and the seconds it took. The expected
answers are known in advance because ShopDemo is deterministic. Demo
1 should report Wireless Headphones at $79.99. Demo 2 should report
subtotal $79.99, shipping $0.00 (free over $50), total $79.99. If a
demo reports something else, the model misread the page. The scripts
print the answer and leave the judgement to you; they do not assert.

## Reports

Every demo run writes one HTML report under `reports/` at the repo
root, named `<tool>-<demo>-<timestamp>.html`, for example
`stagehand-demo-find-price-20261128-193000Z.html`. Open it in a
browser. It holds the demo name, the model, the start and finish
times, the expected answer next to the reported one, one row per step
with its time, and an outcome banner: matched, mismatched, or error.
The report records the run; it never fails it. The files are local
only: `reports/` is gitignored, so nothing is committed.

## The model

Both sides read `OLLAMA_MODEL`. browser-use defaults to
`qwen3-coder:30b`, text-only, which completed its demo 1 in 5 steps
(149 seconds, Judge success) on 2026-11-28, the day it was pulled,
after qwen3-vl:8b could not finish one step in 1704 seconds and
qwen2.5-coder:7b and qwen3:8b both failed on code and format;
Stagehand defaults to `qwen2.5-coder:7b`, the non-thinking coder that
completed its demo 1 in 167 seconds on 2026-11-28, after qwen3-vl:8b
could not finish one observe call in 30 minutes. The fallback is
`llama3.1:8b`, text-only. Swap models without touching any demo code:

```
OLLAMA_MODEL=llama3.1:8b .venv/bin/python browser-use/demo_find_price.py
cd stagehand && OLLAMA_MODEL=llama3.1:8b npm run demo:find-price
```

## Vision (browser-use, opt-in)

Vision is off by default: the default model is text-only, and
sending it screenshots fails. To try vision, pair a vision model
with the switch:

```
OLLAMA_MODEL=qwen3-vl:8b OLLAMA_VISION=1 .venv/bin/python browser-use/demo_find_price.py
```

On this CPU the vision demos never completed one step: five
300-second per-request timeouts and the 1700-second overall cap,
0 steps in 1704 seconds on Nov 27. The text-only runs that were
tried before the switch also failed: qwen2.5-coder:7b answered in
the old 0.x action-plan format instead of REPL code, and qwen3:8b
wrote the format right but kept breaking on the same JavaScript
selector.

## How each tool talks to Ollama

browser-use 1.0 removed `ChatOllama`. The Ollama path is its
`ChatOpenAI` pointed at Ollama's own OpenAI-compatible endpoint,
`http://localhost:11434/v1`, with a dummy api key value the endpoint
requires and ignores. See `browser-use/ollama_llm.py`.

Stagehand 4.5 has no `llmClient` option and no built-in Ollama
support. Its built-in model takes five hosted providers only, with an
API key and no base URL field. The Ollama path is a custom client: a
`generate` function handed to Stagehand, which posts the messages to
Ollama's native chat endpoint at `http://localhost:11434/api/chat`,
with thinking off (`think: false`) and a 32,768-token context
window. See `stagehand/src/ollama-client.ts`. That function is also
where the two unproven bits live: screenshots are sent as base64
image entries, and `extract` asks for JSON through native
`format: "json"` plus the schema in the system prompt. If the model
answers a structured request in prose instead, the demo fails loudly
rather than returning a guess.

## Tests

The suite needs no Ollama, no Chrome, and no ShopDemo. Model calls
are never made; the demos are imported, not run. The runner calls
the preflight script first, which installs any missing pip or npm
deps from the lockfiles. Skip that step when you already know the
setup is fine:

```
PYTHON=.venv/bin/python bash run_tests.sh
PYTHON=.venv/bin/python bash run_tests.sh --skip-preflight
```

Call it through `bash`: the script lands non-executable on a fresh
clone, because the GitHub API push drops the exec bit, and
`./run_tests.sh` fails with permission denied until someone runs
`chmod +x` on it.

## Layout

```
browser-use/        Python demos, requirements.txt, requirements.lock
stagehand/          TypeScript demos, package.json, package-lock.json
scripts/            preflight.py: setup checks, fix commands
tests/              pytest suite (24 tests)
.github/workflows/  CI, run on push and pull request
```

## Versions

browser-use 1.0.9, Stagehand 4.5.0, Node 22.18 or newer, Python
3.11 or newer. The lockfiles are generated from real installs and
kept in sync with the manifests; CI checks that.
