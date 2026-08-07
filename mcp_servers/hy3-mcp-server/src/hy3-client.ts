import OpenAI from "openai";
import { config } from "./config.js";

const client = new OpenAI({
  baseURL: config.hy3.baseUrl,
  apiKey: config.hy3.apiKey,
});

export interface Hy3CompletionOptions {
  messages: { role: string; content: string }[];
  temperature?: number;
  maxTokens?: number;
  reasoningEffort?: "low" | "medium" | "high";
  thinking?: boolean;
  responseFormat?: { type: "text" | "json_object" | "json_schema"; json_schema?: any };
  mode?: "chat" | "responses";
}

export async function hy3Complete(options: Hy3CompletionOptions): Promise<string> {
  return (options.mode ?? config.hy3.mode) === "responses"
    ? hy3Responses(options)
    : hy3Chat(options);
}

async function hy3Chat(options: Hy3CompletionOptions): Promise<string> {
  const body: any = {
    model: config.hy3.model,
    messages: options.messages,
    temperature: options.temperature ?? 0.7,
    max_tokens: options.maxTokens ?? 16384,
  };

  if (options.reasoningEffort) {
    body.reasoning_effort = options.reasoningEffort;
  }

  if (options.thinking !== undefined) {
    body.thinking = { type: options.thinking ? "enabled" : "disabled" };
  }

  if (options.responseFormat) {
    body.response_format = options.responseFormat;
  }

  const response = await client.chat.completions.create(body as any);
  return response.choices[0]?.message?.content || "";
}

async function hy3Responses(options: Hy3CompletionOptions): Promise<string> {
  const systemPrompt = options.messages
    .filter((m) => m.role === "system")
    .map((m) => m.content)
    .join("\n\n");

  const conversation = options.messages.filter((m) => m.role !== "system");
  const input: any =
    conversation.length === 1
      ? conversation[0].content
      : conversation.map((m) => ({ role: m.role, content: m.content }));

  const body: any = {
    model: config.hy3.model,
    instructions: systemPrompt || "You are a helpful assistant.",
    input,
    stream: false,
    max_output_tokens: options.maxTokens ?? 16384,
  };

  if (options.temperature !== undefined) {
    body.temperature = options.temperature;
  }

  if (options.reasoningEffort) {
    body.reasoning_effort = options.reasoningEffort;
  }

  if (options.thinking !== undefined) {
    body.thinking = { type: options.thinking ? "enabled" : "disabled" };
  }

  if (options.responseFormat) {
    body.response_format = options.responseFormat;
  }

  const response = (await client.responses.create(body as any)) as any;
  return response.output_text || "";
}