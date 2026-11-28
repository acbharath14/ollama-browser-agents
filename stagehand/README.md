# Stagehand demos

Two demos of the Stagehand TypeScript SDK, both driving the local
ShopDemo store with a local Ollama model. No hosted API, no API key,
no Browserbase cloud.

## Setup (iMac)

```
npm install
```

Then start the three things the demos need. Ollama and ShopDemo in
two terminals:

```
ollama list
ollama pull qwen2.5-coder:7b
```

Only start a server with `ollama serve` in its own terminal if
`ollama list` cannot reach one: the Ollama app starts at login and
already holds port 11434, so serving again fails with address
already in use.

```
cd ~/Documents/ai-playwright-framework
npm run serve:shop
```

And have Google Chrome installed and closed, or at least not busy.
Stagehand v4 runs as a Chrome extension inside a real Chrome you
already have. It does not manage its own browser and it cannot run
headless, so the browser window stays visible while a demo runs.
If Stagehand cannot find Chrome, set its path first:

```
export CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
```

## Run

```
npm run demo:find-price
npm run demo:add-to-cart
```

Each demo prints its answer and the seconds spent. Type-check the
code without running a demo with `npm run typecheck`.

The Ollama client logs each model call to stderr as `[ollama] ...`
with the request size and the elapsed time, so a failed call shows
how far it got before failing.

## The model

Both demos read `OLLAMA_MODEL` (default `qwen2.5-coder:7b`). The
default is the non-thinking coder: on 2026-11-28 it completed demo 1
in 167 seconds, while qwen3-vl:8b, the thinking vision model, could
not finish one observe call in 30 minutes. The text-only fallback
is `llama3.1:8b`. Swap models without touching the demo code:

```
OLLAMA_MODEL=llama3.1:8b npm run demo:find-price
```

The model calls carry a 30-minute timeout (`OLLAMA_TIMEOUT_MS`,
in milliseconds). Node's fetch gives up after 300 seconds by
default, so the default here is 30 minutes as a guard for a slow
machine. The client also tells Ollama not to think (`think: false`)
and gives each call a 32,768-token context window, both through
Ollama's native chat endpoint: the OpenAI-compatible endpoint
ignores both settings. That mattered when the default was the
thinking model: on 2026-11-28 an observe call with qwen3-vl:8b came
back 200 with an empty reply after 724 seconds because the thinking
trace filled the default 4,096-token window, and a later call ran
the full 30 minutes without answering at all.

## How Ollama connects

Stagehand 4.5 has no built-in Ollama option. Its built-in `model`
takes five hosted providers only, with an API key and no base URL
field. The Ollama path is the custom client: `model: { generate }`,
a function you hand Stagehand. `src/ollama-client.ts` is that
function. It translates Stagehand's messages (text parts and
screenshot image parts) into Ollama's native chat format and posts
them to Ollama's native endpoint at
`http://localhost:11434/api/chat`, with thinking off and a
32,768-token context window.

Two things about that path are unproven, and the code says so where
it matters:

- Vision: the screenshots reach the model as base64 entries in the
  message's `images` array, but whether qwen3-vl:8b answers
  Stagehand's questions from them has not been measured yet, and it
  could not finish one observe call in 30 minutes, which is why it
  is not the default. The default coder is text-only, so image
  parts are not used with it.
- Structured output: `extract` asks for JSON through native
  `format: "json"` plus the schema in the system prompt. Whether
  the local model returns clean JSON is unproven too. If it answers
  in prose instead, the demo fails loudly instead of returning a
  guess.

## Expected answers

ShopDemo is deterministic, so the right answers are known in advance.
Demo 1 should report Wireless Headphones at $79.99. Demo 2 should
report subtotal $79.99, shipping $0.00 (free over $50), total
$79.99. If a demo reports something else, the model misread the
page. The scripts print the answer and leave the judgement to you;
they do not assert.

Demo 2 also verifies its own steps instead of trusting the model:
after login it checks the nav shows the demo account email, and
after the add it checks the cart count is 1. Both are plain reads of
the page, not model calls, and both appear as verify steps in the
report. A failed check stops the run before the extract, and the
report records it as an error naming the check.

The add itself is a direct Playwright click on the Add to cart
button, not a model act: the model act missed the button three times,
reporting done while the cart count stayed 0. The button is a plain
form submit with a stable test id, so the demo clicks it directly and
waits for the redirect to the cart. The login typing, observation,
and extraction still run through the model.

## Reports

Every demo run writes one HTML report under `reports/` at the repo
root, named `stagehand-<demo>-<timestamp>.html`. Open it in a
browser. It holds the demo name, the model, the start and finish
times, the expected answer next to the reported one, one row per step
(navigate, observe, act, verify, extract) with its time, and an outcome
banner: matched, mismatched, or error. An extract step shows as
incomplete when its fields come back blank, so an empty cart reads as
an incomplete extract instead of empty values. The report records the
run; it never fails it. The files are local only: `reports/` is
gitignored.
