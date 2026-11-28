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
 * What this client does: it translates those parts into OpenAI chat
 * messages and posts them to Ollama's own OpenAI-compatible endpoint
 * at http://localhost:11434/v1/chat/completions. Nothing here talks
 * to a hosted API and no API key exists anywhere.
 *
 * Honest limits, stated here and in the README because they decide
 * whether the demos work:
 * - Vision through this path is unproven. The image parts reach the
 *   model as data-URI image_url entries, but whether qwen3-vl:8b
 *   answers Stagehand's questions from them has not been measured.
 * - Structured output is requested with `response_format:
 *   json_object` plus the schema inlined in the system prompt.
 *   Whether the local model returns clean JSON for `extract` is
 *   unproven too. If it does not, `extract` fails loudly instead of
 *   returning a guess.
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
type OpenAIMessage = {
  role: "user" | "assistant" | "system";
  content: string | OpenAIContentPart[];
};

type OpenAIContentPart =
  | { type: "text"; text: string }
  | { type: "image_url"; image_url: { url: string } };

function toOpenAIContent(
  parts: GenerateRequest["messages"][number]["content"],
): OpenAIContentPart[] {
  const out: OpenAIContentPart[] = [];
  const list = Array.isArray(parts) ? parts : [parts];
  for (const part of list) {
    if (part.type === "text") {
      out.push({ type: "text", text: part.text });
    } else if (part.type === "image") {
      out.push({
        type: "image_url",
        image_url: { url: `data:${part.mimeType};base64,${part.data}` },
      });
    } else if (part.type === "tool_result") {
      for (const inner of part.content) {
        if (inner.type === "text") {
          out.push({ type: "text", text: inner.text });
        } else {
          out.push({
            type: "image_url",
            image_url: {
              url: `data:${inner.mimeType};base64,${inner.data}`,
            },
          });
        }
      }
    } else {
      // tool_use: this client does not execute tools. The call is
      // reported back as text and the model answers in plain text.
      out.push({
        type: "text",
        text: `[tool call requested: ${part.name}]`,
      });
    }
  }
  return out;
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
  // with HeadersTimeoutError. 30 minutes by default.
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
      const messages: OpenAIMessage[] = [];
      if (systemParts.length > 0) {
        messages.push({ role: "system", content: systemParts.join("\n\n") });
      }
      for (const message of request.messages) {
        messages.push({
          role: message.role,
          content: toOpenAIContent(message.content),
        });
      }
      const body: Record<string, unknown> = {
        model,
        messages,
        temperature: request.temperature ?? 0,
        stream: false,
      };
      if (wantsJson) {
        body.response_format = { type: "json_object" };
      }
      const startedAt = Date.now();
      const payload = JSON.stringify(body);
      console.error(
        `[ollama] POST ${baseUrl}/v1/chat/completions bodyBytes=${payload.length}`,
      );
      let res: Response;
      try {
        res = await fetch(`${baseUrl}/v1/chat/completions`, {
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
        choices?: Array<{ message?: { content?: string | null } }>;
      };
      const text = data.choices?.[0]?.message?.content ?? "";
      if (!text) {
        throw new Error("Ollama returned an empty reply");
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
