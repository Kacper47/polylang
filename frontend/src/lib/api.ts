import type { components } from "./api-types";

type Schemas = components["schemas"];
export type SetOut = Schemas["SetOut"];
export type WordOut = Schemas["WordOut"];
export type LanguageOut = Schemas["LanguageOut"];
export type LanguageCode = Schemas["LanguageCode"];
export type MetaOut = Schemas["MetaOut"];
export type GenerateRequest = Schemas["GenerateRequest"];
export type Kind = Schemas["Kind"];
export type ErrorCode = Schemas["ErrorCode"] | "NETWORK_ERROR";

export class ApiError extends Error {
  constructor(
    public readonly code: ErrorCode,
    public readonly status: number,
    public readonly retryAfterSeconds?: number,
    public readonly fields: string[] = [],
  ) {
    super(code);
  }
}

/** Fetch JSON; non-2xx answers become an ApiError carrying the backend's error code. */
export async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, { ...init, cache: "no-store" });
  } catch {
    throw new ApiError("NETWORK_ERROR", 0);
  }
  if (response.ok) return (await response.json()) as T;

  const body = (await response.json().catch(() => null)) as Schemas["ErrorOut"] | null;
  const retryAfter = Number(response.headers.get("retry-after")) || undefined;
  throw new ApiError(body?.error?.code ?? "INTERNAL_ERROR", response.status, retryAfter, body?.error?.fields);
}

/** Browser side: a relative URL, proxied to FastAPI by the rewrite in next.config.ts. */
export function createSet(body: GenerateRequest): Promise<SetOut> {
  return requestJson<SetOut>("/api/sets", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
}

/** Add up to `count` words to an existing set (same languages, context and type). */
export function appendWords(setId: string, count: number): Promise<SetOut> {
  return requestJson<SetOut>(`/api/sets/${encodeURIComponent(setId)}/words`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ count }),
  });
}
