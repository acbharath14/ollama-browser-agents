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
ollama serve
ollama pull qwen3-vl:8b
```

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
