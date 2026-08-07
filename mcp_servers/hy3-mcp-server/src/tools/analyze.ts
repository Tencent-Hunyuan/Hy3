import { hy3Complete } from "../hy3-client.js";

export interface AnalyzeOptions {
  content: string;
  instruction?: string;
  thinking?: boolean;
}

export async function analyzeWithHy3(options: AnalyzeOptions): Promise<string> {
  const userMessage = options.instruction
    ? `Context:\n${options.content}\n\nTask: ${options.instruction}`
    : options.content;

  const result = await hy3Complete({
    messages: [
      {
        role: "system",
        content: "You are a precise analytical assistant. Think step by step and provide clear, structured analysis. Support your conclusions with evidence from the given context."
      },
      { role: "user", content: userMessage }
    ],
    temperature: 0.3,
    reasoningEffort: "high",
    thinking: options.thinking ?? true,
  });

  return result;
}
