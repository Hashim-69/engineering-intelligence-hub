// ---------------------------------------------------------------------------
// Typed fetch wrappers for the Next.js API proxy routes.
// ---------------------------------------------------------------------------

export interface QueryResponse {
  answer: string;
  sources: string[];
  model: string;
}

export interface IngestResponse {
  message: string;
  filename: string;
  doc_type: string;
  chunks: number;
}

export interface HistoryEntry {
  id: string;
  question: string;
  answer: string;
  sources: string[];
  model: string | null;
  created_at: string;
}

// ---------------------------------------------------------------------------
// Query
// ---------------------------------------------------------------------------

export async function sendQuery(question: string): Promise<QueryResponse> {
  const res = await fetch("/api/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error ?? err.detail ?? "Query failed");
  }

  return res.json();
}

// ---------------------------------------------------------------------------
// Ingest
// ---------------------------------------------------------------------------

export async function ingestFile(file: File): Promise<IngestResponse> {
  const form = new FormData();
  form.append("file", file);

  const res = await fetch("/api/ingest", {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ error: res.statusText }));
    throw new Error(err.error ?? err.detail ?? "Upload failed");
  }

  return res.json();
}

// ---------------------------------------------------------------------------
// History
// ---------------------------------------------------------------------------

export async function fetchHistory(): Promise<HistoryEntry[]> {
  const res = await fetch("/api/history");
  if (!res.ok) return [];
  return res.json();
}
