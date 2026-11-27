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
the model, not necessarily the tool. Stagehand vision through Ollama's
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

Start Ollama and pull the model (6.1 GB, first time only):

```
ollama serve
ollama pull qwen3-vl:8b
```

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

Stagehand:

```
npm run demo:find-price
npm run demo:add-to-cart
```

Each demo prints its answer and the seconds it took. The expected
answers are known in advance because ShopDemo is deterministic. Demo
1 should report Wireless Headphones at $79.99. Demo 2 should report
subtotal $79.99, shipping $0.00 (free over $50), total $79.99. If a
demo reports something else, the model misread the page. The scripts
print the answer and leave the judgement to you; they do not assert.

## The model

Both sides read `OLLAMA_MODEL` and default to `qwen3-vl:8b`. The
fallback is `llama3.1:8b`, text-only. Swap models without touching
any demo code:

```
OLLAMA_MODEL=llama3.1:8b .venv/bin/python browser-use/demo_find_price.py
OLLAMA_MODEL=llama3.1:8b npm run demo:find-price
```

## How each tool talks to Ollama

browser-use 1.0 removed `ChatOllama`. The Ollama path is its
`ChatOpenAI` pointed at Ollama's own OpenAI-compatible endpoint,
`http://localhost:11434/v1`, with a dummy api key value the endpoint
requires and ignores. See `browser-use/ollama_llm.py`.

Stagehand 4.5 has no `llmClient` option and no built-in Ollama
support. Its built-in model takes five hosted providers only, with an
API key and no base URL field. The Ollama path is a custom client: a
`generate` function handed to Stagehand, which posts the messages to
`http://localhost:11434/v1/chat/completions`. See
`stagehand/src/ollama-client.ts`. That function is also where the two
unproven bits live: screenshots are sent as image parts, and
`extract` asks for JSON through `response_format: json_object` plus
the schema in the system prompt. If the model answers a structured
request in prose instead, the demo fails loudly rather than returning
a guess.

## Tests

The suite needs no Ollama, no Chrome, and no ShopDemo. Model calls
are never made; the demos are imported, not run. The runner calls
the preflight script first, which installs any missing pip or npm
deps from the lockfiles. Skip that step when you already know the
setup is fine:

```
PYTHON=.venv/bin/python ./run_tests.sh
PYTHON=.venv/bin/python ./run_tests.sh --skip-preflight
```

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
