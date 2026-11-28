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
ollama serve
ollama pull qwen3-vl:8b
```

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

Both demos read `OLLAMA_MODEL` (default `qwen3-vl:8b`). The fallback
is `llama3.1:8b`, text-only. Swap models without touching the demo
code:

```
OLLAMA_MODEL=llama3.1:8b npm run demo:find-price
```

The model calls carry a 30-minute timeout (`OLLAMA_TIMEOUT_MS`,
in milliseconds). Node's fetch gives up after 300 seconds by
default, and a thinking model on CPU takes longer than that to
finish one reply, so the default here is 30 minutes. The client
also tells Ollama not to think (`think: false`) and gives each call
a 32,768-token context window, both through Ollama's native chat
endpoint: the OpenAI-compatible endpoint ignores both settings, and
on 2026-11-28 an observe call came back 200 with an empty reply
after 724 seconds because the thinking trace filled the default
4,096-token window.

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
  Stagehand's questions from them has not been measured yet.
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
