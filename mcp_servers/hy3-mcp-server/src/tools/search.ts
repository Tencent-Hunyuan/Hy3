import { config } from "../config.js";

export interface SearchResult {
  title: string;
  url: string;
  content: string;
}

export async function searchWeb(query: string, maxResults: number = 5): Promise<SearchResult[]> {
  if (!config.tavily.apiKey) {
    return [{ title: "Search API Not Configured", url: "", content: "Set TAVILY_API_KEY in .env to enable web search. Falling back to Hy3 knowledge." }];
  }

  try {
    const response = await fetch("https://api.tavily.com/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        api_key: config.tavily.apiKey,
        query,
        max_results: maxResults,
        include_answer: false,
      }),
    });

    if (!response.ok) throw new Error(`Tavily API error: ${response.status}`);

    const data = await response.json() as any;
    return (data.results || []).map((r: any) => ({
      title: r.title || "",
      url: r.url || "",
      content: r.content || "",
    }));
  } catch (error) {
    console.error("Search failed:", error);
    return [{ title: "Search Error", url: "", content: `Search failed: ${error}. Using Hy3 direct knowledge.` }];
  }
}
