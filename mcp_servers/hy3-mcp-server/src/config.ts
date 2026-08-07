import dotenv from "dotenv";
dotenv.config();

export const config = {
  hy3: {
    baseUrl: process.env.HY3_API_BASE_URL || "https://tokenhub.tencentmaas.com/v1",
    apiKey: process.env.HY3_API_KEY || "",
    model: process.env.HY3_MODEL || "hy3",
    mode: process.env.HY3_API_MODE || "chat",
  },
  tavily: {
    apiKey: process.env.TAVILY_API_KEY || "",
  },
};

if (!config.hy3.apiKey) {
  console.error("Error: HY3_API_KEY environment variable is required.");
  console.error("Copy .env.example to .env and set your API key.");
  process.exit(1);
}