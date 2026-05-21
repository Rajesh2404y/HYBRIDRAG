import axios from "axios";
import { useAppStore } from "../stores/appStore";

export const API_URL = import.meta.env.VITE_API_URL || "/api";

export const api = axios.create({ baseURL: API_URL });

api.interceptors.request.use((config) => {
  const token = useAppStore.getState().token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    if (error?.response?.status === 401) useAppStore.getState().setToken(null);
    return Promise.reject(error);
  }
);

export async function getAIHealth(): Promise<{ provider: string; model: string }> {
  try {
    const res = await fetch(`${API_URL}/health/ai`);
    return await res.json();
  } catch {
    return { provider: "local", model: "knowledge-engine" };
  }
}

export async function streamChat(
  body: { chat_id: string | null; collection_id: string | null; message: string },
  onEvent: (event: any) => void
) {
  const token = useAppStore.getState().token;
  const response = await fetch(`${API_URL}/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify(body)
  });
  if (!response.ok || !response.body) throw new Error("Streaming request failed");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() || "";
    for (const raw of events) {
      const line = raw.split("\n").find((item) => item.startsWith("data: "));
      if (line) onEvent(JSON.parse(line.slice(6)));
    }
  }
}

