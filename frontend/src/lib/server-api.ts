import { cache } from "react";

import { ApiError, type LanguageOut, type MetaOut, type SetOut, requestJson } from "./api";

// Server components talk to FastAPI directly over the internal network (in Docker: http://api:8000).
// Read at request time, unlike the rewrite target, which is fixed at build time.
const base = () => process.env.API_INTERNAL_URL ?? "http://localhost:8000";

export const getLanguages = cache(() => requestJson<LanguageOut[]>(`${base()}/api/languages`));
export const getMeta = cache(() => requestJson<MetaOut>(`${base()}/api/meta`));

/** `cache` dedupes the call made by generateMetadata and by the page itself. */
export const getSet = cache(async (id: string): Promise<SetOut | null> => {
  try {
    return await requestJson<SetOut>(`${base()}/api/sets/${encodeURIComponent(id)}`);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) return null;
    throw error;
  }
});
