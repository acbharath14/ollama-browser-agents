# browser-use demos

Two demos of the browser-use Python agent, both driving the local
ShopDemo store with a local Ollama model. No hosted API, no API key.

## Setup (iMac)

```
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/browser-use install
```

`browser-use install` downloads the Chromium build the agent drives.
It needs `uv` (`uvx`), or else run `pip install playwright` and then
`playwright install chromium`, which puts Chromium in the same cache
browser-use looks in.

Then start the two things the demos need, in two terminals:

```
ollama pull qwen3-vl:8b
```

If Ollama already runs at login through the macOS app, it already
holds port 11434. Running `ollama serve` again then fails with
address already in use. Skip it and pull directly against the
running server.

```
cd ~/Documents/ai-playwright-framework
npm run serve:shop
```

## Run

```
.venv/bin/python demo_find_price.py
.venv/bin/python demo_add_to_cart.py
```

Each demo prints the steps taken, the seconds spent, whether the run
succeeded, and the agent's answer. The browser window stays visible
so you can watch the agent work.

## The model

Both demos read `OLLAMA_MODEL` (default `qwen3-vl:8b`). The fallback
is `llama3.1:8b`, text-only. Swap models without touching the demo
code:

```
OLLAMA_MODEL=llama3.1:8b .venv/bin/python demo_find_price.py
```

## Text-only retry

Live result, Nov 27 on the 2017 iMac: the vision demos never
completed one step. Demo 1 hit five 300-second per-request timeouts
and the 1700-second overall cap, 0 steps in 1704 seconds. Every step
sends a screenshot to the vision model, and on this CPU the model
cannot finish one response inside 300 seconds. To retry text-only,
set `OLLAMA_VISION=0` and pair it with the text model `qwen3:8b`:

```
OLLAMA_MODEL=qwen3:8b OLLAMA_VISION=0 .venv/bin/python demo_find_price.py
OLLAMA_MODEL=qwen3:8b OLLAMA_VISION=0 .venv/bin/python demo_add_to_cart.py
```

With vision off, no screenshot reaches the model, only page text.
Vision stays on by default. This retry is unproven: it has not been
tried live yet.

## How Ollama connects

browser-use 1.0 removed `ChatOllama`. The demos use `ChatOpenAI`
pointed at Ollama's own OpenAI-compatible endpoint,
`http://localhost:11434/v1` (see `ollama_llm.py`). The `api_key`
value `ollama` is a dummy the endpoint requires and ignores. It is
not a real secret.

## Expected answers

ShopDemo is deterministic, so the right answers are known in advance.
Demo 1 should report Wireless Headphones at $79.99. Demo 2 should
report one Wireless Headphones, subtotal $79.99, shipping $0.00
(free over $50), total $79.99. If a demo reports something else, the
agent misread the page. The scripts print the answer and leave the
judgement to you; they do not assert.

## Reports

Every demo run writes one HTML report under `reports/` at the repo
root, named `browser-use-<demo>-<timestamp>.html`. Open it in a
browser. It holds the demo name, the model, the start and finish
times, the expected answer next to the reported one, one row for the
agent run with its time and model-request count, and an outcome
banner: matched, mismatched, or error. browser-use 1.0 runs Python
cells and exposes no per-step breakdown, so the steps table carries
one row for the whole agent run instead of one row per step. The
report records the run; it never fails it. The files are local only:
`reports/` is gitignored.
