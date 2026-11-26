"use client";

import { useMemo, useSyncExternalStore } from "react";

export type RecentSet = {
  id: string;
  title: string;
  createdAt: string;
  // Added later: older entries may lack them, so the list renders without.
  learn?: string;
  translation?: string;
  count?: number;
  kind?: "words" | "phrases";
  demo?: boolean;
};

const KEY = "polylang.recent";
const LIMIT = 8;
const EVENT = "polylang:recent";

function parse(raw: string | null): RecentSet[] {
  try {
    const parsed: unknown = JSON.parse(raw ?? "[]");
    return Array.isArray(parsed)
      ? parsed.filter(
          (e): e is RecentSet =>
            typeof e?.id === "string" && typeof e?.title === "string" && typeof e?.createdAt === "string",
        )
      : [];
  } catch {
    return [];
  }
}

function read(): string | null {
  try {
    return window.localStorage.getItem(KEY);
  } catch {
    return null; // storage disabled
  }
}

function write(list: RecentSet[] | null) {
  try {
    if (list) window.localStorage.setItem(KEY, JSON.stringify(list));
    else window.localStorage.removeItem(KEY);
  } catch {
    // storage full or disabled: recent sets are only a convenience
  }
  window.dispatchEvent(new Event(EVENT));
}

export function addRecent(entry: RecentSet) {
  write([entry, ...parse(read()).filter((e) => e.id !== entry.id)].slice(0, LIMIT));
}

export function clearRecent() {
  write(null);
}

function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange); // other tabs
  window.addEventListener(EVENT, onChange); // this tab
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(EVENT, onChange);
  };
}

const SERVER = "\u0000server";

/** null while rendering on the server: localStorage exists only in the browser. */
export function useRecentSets(): RecentSet[] | null {
  const raw = useSyncExternalStore(
    subscribe,
    () => read() ?? "",
    () => SERVER,
  );
  return useMemo(() => (raw === SERVER ? null : parse(raw)), [raw]);
}
