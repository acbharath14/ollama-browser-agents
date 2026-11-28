/**
 * Shared settings for the Stagehand demos.
 *
 * Everything comes from the environment, with the same defaults the repo
 * uses everywhere. The model name is never hardcoded in task code: set
 * OLLAMA_MODEL to swap models without touching a demo.
 */
export const OLLAMA_MODEL = process.env.OLLAMA_MODEL ?? "qwen2.5-coder:7b";
export const OLLAMA_BASE_URL =
  process.env.OLLAMA_BASE_URL ?? "http://127.0.0.1:11434";
export const OLLAMA_TIMEOUT_MS = Number(
  process.env.OLLAMA_TIMEOUT_MS ?? 30 * 60 * 1000,
);
export const SHOP_URL = process.env.SHOP_URL ?? "http://127.0.0.1:4322";

/**
 * Path to the Chrome binary. Optional: when unset, Stagehand locates
 * the installed Chrome itself. Set it only if the launch cannot find
 * Chrome, for example CHROME_PATH=/Applications/Google Chrome.app/Contents/MacOS/Google Chrome
 * Preflight prints the Chrome path it found, so copy that value.
 */
export const CHROME_PATH = process.env.CHROME_PATH ?? undefined;
