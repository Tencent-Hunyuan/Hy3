import { searchWeb } from "./search.js";
import { analyzeWithHy3 } from "./analyze.js";

export interface ResearchOptions {
  topic: string;
  depth?: "quick" | "standard" | "deep";
}

export async function deepResearch(options: ResearchOptions): Promise<{ report: string; sources: { title: string; url: string }[] }> {
  const { topic, depth = "standard" } = options;
  const maxResults = depth === "quick" ? 3 : depth === "deep" ? 8 : 5;

  // Step 1: Gather information
  const searchResults = await searchWeb(topic, maxResults);

  // Step 2: Build context
  const context = searchResults
    .filter(r => r.content)
    .map((r, i) => `[Source ${i + 1}] ${r.title}\n${r.content.slice(0, 2000)}`)
    .join("\n\n");

  // Step 3: Analyze & generate report
  const report = await analyzeWithHy3({
    content: context || `Topic: ${topic}`,
    instruction: `Conduct a thorough research on the topic: "${topic}".

Structure your response as follows:

## Executive Summary
(2-3 sentence overview)

## Key Findings
- Finding 1 with evidence
- Finding 2 with evidence
- Finding 3 with evidence

## Analysis
(Detailed analysis of findings, connections, and implications)

## Conclusions
(Actionable takeaways)

---
Research Depth: ${depth}
Sources: ${searchResults.filter(r => r.url).length} external sources consulted.`,
    thinking: depth !== "quick",
  });

  return {
    report,
    sources: searchResults.filter(r => r.url).map(r => ({ title: r.title, url: r.url })),
  };
}
