import "dotenv/config";

const API_BASE_URL = process.env.HY3_API_BASE_URL || "https://tokenhub.tencentmaas.com/v1";
const API_KEY = process.env.HY3_API_KEY || "";
const MODEL = process.env.HY3_MODEL || "hy3";

if (!API_KEY) {
  console.error("HY3_API_KEY is required. Copy .env.example to .env first.");
  process.exit(1);
}

async function callHy3(path, body) {
  const response = await fetch(`${API_BASE_URL}/${path}`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });

  const text = await response.text();
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    data = { raw: text };
  }

  console.log(`\n[${path}] HTTP ${response.status}`);
  console.log(JSON.stringify(data, null, 2));

  if (!response.ok) {
    throw new Error(`${path} failed: ${text}`);
  }
  return data;
}

const chat = await callHy3("chat/completions", {
  model: MODEL,
  messages: [
    { role: "system", content: "You are a helpful assistant." },
    { role: "user", content: "你好" },
  ],
  stream: false,
});
console.log("chat answer:", chat.choices?.[0]?.message?.content ?? "");

const responses = await callHy3("responses", {
  model: MODEL,
  instructions: "You are a helpful assistant.",
  input: "你好",
  stream: false,
});
console.log("responses answer:", responses.output_text ?? "");