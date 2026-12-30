const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL?.trim() ||
  (import.meta.env.DEV ? "http://127.0.0.1:8000" : "")
).replace(/\/+$/, "");

export interface Source {
  chunk_id: string;
  page_number: number;
  score: number;
}

export interface AskResponse {
  question: string;
  answer: string;
  sources: Source[];
}

export interface HealthResponse {
  status: "online" | "degraded";
  backend: string;
  ollama: string;
  model: string;
  message: string;
}

function requireApiUrl(): string {
  if (!API_BASE_URL) {
    throw new Error(
      "The AI backend URL has not been configured for this website yet."
    );
  }
  return API_BASE_URL;
}

export async function checkBackend(): Promise<HealthResponse> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 7000);

  try {
    const response = await fetch(`${requireApiUrl()}/health`, {
      method: "GET",
      signal: controller.signal,
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`Backend health check returned ${response.status}.`);
    }

    return (await response.json()) as HealthResponse;
  } finally {
    window.clearTimeout(timeout);
  }
}

export async function askQuestion(question: string): Promise<AskResponse> {
  const controller = new AbortController();
  // Qwen may need more than a minute on a laptop. Keep a generous timeout.
  const timeout = window.setTimeout(() => controller.abort(), 300000);

  try {
    const response = await fetch(`${requireApiUrl()}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
      signal: controller.signal,
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(
        typeof result.detail === "string"
          ? result.detail
          : `The backend returned ${response.status}.`
      );
    }

    return result as AskResponse;
  } finally {
    window.clearTimeout(timeout);
  }
}
