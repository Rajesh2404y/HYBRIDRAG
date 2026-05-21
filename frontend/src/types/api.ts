export type Collection = {
  id: string;
  name: string;
  description: string;
  color: string;
  document_count: number;
  created_at: string;
  updated_at: string;
};

export type Document = {
  id: string;
  collection_id: string;
  filename: string;
  size_bytes: number;
  page_count: number;
  status: "queued" | "processing" | "ready" | "failed";
  error: string;
  created_at: string;
};

export type Citation = {
  document_id: string;
  filename: string;
  page_number: number;
  chunk_id: string;
  evidence: string;
  score: number;
};

export type WebSource = {
  title: string;
  url: string;
  snippet: string;
  published_date: string;
};

export type Chat = {
  id: string;
  collection_id: string | null;
  title: string;
  summary: string;
  created_at: string;
  updated_at: string;
};

export type Message = {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  citations: Citation[];
  web_sources: WebSource[];
  retrieval_trace: Record<string, unknown> & { retrieval?: boolean; web_sources?: WebSource[] };
  created_at: string;
};

export type SearchResult = {
  chunk_id: string;
  document_id: string;
  filename: string;
  page_number: number;
  content: string;
  score: number;
  confidence: "high" | "medium" | "low";
  highlights: string[];
};

