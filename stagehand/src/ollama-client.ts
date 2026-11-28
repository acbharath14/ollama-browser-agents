/**
 * Ollama as the model behind Stagehand 4.5.
 *
 * Stagehand 4.5 has no built-in Ollama option. Its built-in `model`
 * takes only five hosted providers (OpenAI, Anthropic, Google, Groq,
 * Cerebras) with an `apiKey`, and no base URL field. The Ollama path
 * is the custom client: `model: { generate }`, where `generate` is a
 * function you hand Stagehand. This file is that function, written
 * against the `ClientLLM` contract in the installed 4.5.0 types.
 *
 * What Stagehand sends: `{ messages, systemPrompt, temperature,
 * stopSequences, responseFormat }`. Messages carry text parts and
 * image parts (screenshots, base64) plus tool parts when a call is in
 * progress. What it expects back: `{ role: "assistant", content:
 * [parts] }`, where a part is text, image, tool_use, or tool_result.
 *
 * What this client does: it translates those parts into Ollama's
 * native chat messages and posts them to Ollama's own native endpoint
 * at http://localhost:11434/api/chat. Nothing here talks to a hosted
 * API and no API key exists anywhere.
 *
 * Why the native endpoint, not the OpenAI-compatible one: the
 * OpenAI-compatible endpoint is partial compatibility. It ignores
 * the `think` flag and the `options.num_ctx` setting, so a thinking model
 * thinks on every call and the context window stays at the server
 * default (4096 tokens on a CPU-only machine). On 2026-11-28 the
 * observe call came back HTTP 200 after 724s with an empty reply:
 * the thinking trace filled the window before any answer was
 * produced. The native endpoint honours both: `think: false` makes
 * the model answer directly, and `options.num_ctx: 32768` gives a
 * long page room. Structured output is requested with native
 * `format: "json"` plus the schema inlined in the system prompt.
 *
 * Honest limits, stated here and in the README because they decide
 * whether the demos work:
 * - Vision through this path is unproven. The image parts reach the
 *   model as base64 entries in the message's `images` array, but
 *   whether qwen3-vl:8b answers Stagehand's questions from them has
 *   not been measured, and it could not finish one observe call in
 *   30 minutes on 2026-11-28, which is why the default model is
 *   the text-only qwen2.5-coder:7b (demo 1 in 167s).
 * - Structured output is requested with `format: "json"` plus the
 *   schema inlined in the system prompt. Whether the local model
 *   returns clean JSON for `extract` is unproven too. If it does not,
 *   `extract` fails loudly instead of returning a guess.
 */
import { Agent, fetch, type Response } from "undici";
import type { ClientLLM } from "@browserbasehq/stagehand";

type GenerateRequest = Parameters<ClientLLM["generate"]>[0];
type JsonValue =
  | string
  | number
  | boolean
  | null
  | JsonValue[]
  | { [key: string]: JsonValue };
type NativeMessage = {
  role: "user" | "assistant" | "system";
  content: string;
  images?: string[];
};

function toNativeMessage(
  role: "user" | "assistant" | "system",
  parts: GenerateRequest["messages"][number]["content"],
): NativeMessage {
  const texts: string[] = [];
  const images: string[] = [];
  const list = Array.isArray(parts) ? parts : [parts];
  for (const part of list) {
    if (part.type === "text") {
      texts.push(part.text);
    } else if (part.type === "image") {
      images.push(part.data);
    } else if (part.type === "tool_result") {
      for (const inner of part.content) {
        if (inner.type === "text") {
          texts.push(inner.text);
        } else {
          images.push(inner.data);
        }
      }
    } else {
      // tool_use: this client does not execute tools. The call is
      // reported back as text and the model answers in plain text.
      texts.push(`[tool call requested: ${part.name}]`);
    }
  }
  const message: NativeMessage = { role, content: texts.join("\n") };
  if (images.length > 0) {
    message.images = images;
  }
  return message;
}

export function ollamaClient(
  model: string,
  baseUrl: string,
  timeoutMs: number = 30 * 60 * 1000,
): ClientLLM {
  // Node's fetch gives up waiting for response headers after 300s by
  // default (undici headersTimeout). A thinking model on CPU takes
  // longer than that to finish before Ollama sends anything back, so
  // the call must carry a longer timeout or it dies at exactly 300s
  // with HeadersTimeoutError. 30 minutes by default. (With think:
  // false below, calls should be far quicker than that; the long
  // timeout stays as a guard for a slow machine.)
  const dispatcher = new Agent({
    headersTimeout: timeoutMs,
    bodyTimeout: timeoutMs,
  });
  return {
    generate: async (request: GenerateRequest) => {
      const systemParts: string[] = [];
      if (request.systemPrompt) {
        systemParts.push(request.systemPrompt);
      }
      const responseFormat = request.responseFormat;
      const wantsJson = responseFormat?.type === "json_schema";
      if (responseFormat?.type === "json_schema") {
        systemParts.push(
          "Respond with JSON only, matching this schema: " +
            JSON.stringify(responseFormat.schema),
        );
      }
      const messages: NativeMessage[] = [];
      if (systemParts.length > 0) {
        messages.push({ role: "system", content: systemParts.join("\n\n") });
      }
      for (const message of request.messages) {
        messages.push(toNativeMessage(message.role, message.content));
      }
      const body: Record<string, unknown> = {
        model,
        messages,
        stream: false,
        think: false,
        options: {
          temperature: request.temperature ?? 0,
          num_ctx: 32768,
        },
      };
      if (wantsJson) {
        body.format = "json";
      }
      const startedAt = Date.now();
      const payload = JSON.stringify(body);
      console.error(
        `[ollama] POST ${baseUrl}/api/chat bodyBytes=${payload.length}`,
      );
      let res: Response;
      try {
        res = await fetch(`${baseUrl}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: payload,
          dispatcher,
        });
      } catch (error) {
        const cause =
          error instanceof Error ? (error.cause ?? error.message) : String(error);
        console.error(
          `[ollama] fetch failed after ${Date.now() - startedAt}ms cause=${cause}`,
        );
        throw error;
      }
      console.error(`[ollama] ${res.status} after ${Date.now() - startedAt}ms`);
      if (!res.ok) {
        const detail = (await res.text()).slice(0, 300);
        throw new Error(`Ollama request failed: ${res.status} ${detail}`);
      }
      const data = (await res.json()) as {
        message?: { content?: string | null };
        done_reason?: string;
        eval_count?: number;
      };
      console.error(
        `[ollama] done_reason=${data.done_reason ?? "?"} eval_count=${data.eval_count ?? "?"}`,
      );
      const text = data.message?.content ?? "";
      if (!text) {
        throw new Error(
          `Ollama returned an empty reply (done_reason=${data.done_reason ?? "unknown"})`,
        );
      }
      if (wantsJson) {
        // Stagehand asked for structured output: the reply must carry
        // the parsed JSON as structuredContent, not just the raw text.
        // A model that answers in prose instead of JSON fails here,
        // loudly, rather than returning a guess.
        let parsed: { [key: string]: JsonValue };
        try {
          parsed = JSON.parse(text) as { [key: string]: JsonValue };
        } catch {
          throw new Error(
            `Ollama did not return JSON for a structured request: ${text.slice(0, 200)}`,
          );
        }
        return {
          role: "assistant",
          content: [{ type: "text", text }],
          outputFormat: "json_schema",
          structuredContent: parsed,
        };
      }
      return {
        role: "assistant",
        content: [{ type: "text", text }],
        outputFormat: "text",
      };
    },
  };
}
