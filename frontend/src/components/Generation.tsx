"use client";

import { useRouter } from "next/navigation";
import { useTranslations } from "next-intl";
import { createContext, useContext, useState, useTransition } from "react";

import { ApiError, type GenerateRequest, type SetOut, appendWords, createSet } from "@/lib/api";
import { addRecent } from "@/lib/recent";

import styles from "./Generation.module.css";

type Action =
  | { type: "new"; body: GenerateRequest; source: "form" | "content" }
  | { type: "append"; setId: string; count: number; source: "form" | "content" };

type GenerationState = {
  /** Shared by the form slider and the "add more" button. */
  count: number;
  setCount: (count: number) => void;
  busy: boolean;
  pending: Action | null;
  error: ApiError | null;
  /** Where the last action was started; the error is shown there. */
  errorSource: Action["source"] | null;
  generate: (body: GenerateRequest, source: Action["source"]) => void;
  append: (setId: string, count: number, source: Action["source"]) => void;
  retry: () => void;
};

const GenerationContext = createContext<GenerationState | null>(null);

export function useGeneration(): GenerationState {
  const value = useContext(GenerationContext);
  if (!value) throw new Error("useGeneration must be used inside <GenerationProvider>");
  return value;
}

function remember(set: SetOut) {
  addRecent({
    id: set.id,
    title: set.context,
    createdAt: set.created_at,
    learn: set.learn_language,
    translation: set.translation_language,
    count: set.words.length,
    kind: set.kind,
    demo: set.demo,
  });
}

/**
 * Holds the request in flight, so the form (left) and the results (right) can show it:
 * skeleton cards while waiting, the error next to the button that was used.
 */
export function GenerationProvider({
  initialCount,
  children,
}: {
  initialCount: number;
  children: React.ReactNode;
}) {
  const router = useRouter();
  const [count, setCount] = useState(initialCount);
  const [requesting, setRequesting] = useState<Action | null>(null);
  const [navigating, startTransition] = useTransition();
  const [lastAction, setLastAction] = useState<Action | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  async function run(action: Action) {
    setRequesting(action);
    setLastAction(action);
    setError(null);
    try {
      if (action.type === "new") {
        const set = await createSet(action.body);
        remember(set);
        startTransition(() => router.push(`/zestaw/${set.id}`));
      } else {
        const set = await appendWords(action.setId, action.count);
        remember(set);
        startTransition(() => router.refresh());
      }
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError("INTERNAL_ERROR", 0));
    } finally {
      setRequesting(null);
    }
  }

  // Skeletons stay until the new page (or refreshed set) has rendered.
  const pending = requesting ?? (navigating ? lastAction : null);

  return (
    <GenerationContext
      value={{
        count,
        setCount,
        busy: pending !== null,
        pending,
        error,
        errorSource: error ? (lastAction?.source ?? null) : null,
        generate: (body, source) => void run({ type: "new", body, source }),
        append: (setId, n, source) => void run({ type: "append", setId, count: n, source }),
        retry: () => lastAction && void run(lastAction),
      }}
    >
      {children}
    </GenerationContext>
  );
}

/** Replaces the page content with placeholder cards while a new set is being generated. */
export function ResultArea({ children }: { children: React.ReactNode }) {
  const { pending } = useGeneration();
  if (pending?.type === "new") return <PendingCards count={pending.body.count ?? 10} mode="new" />;
  return <>{children}</>;
}

/** Placeholder cards under the list while more words are being added. */
export function AppendPlaceholder() {
  const { pending } = useGeneration();
  if (pending?.type !== "append") return null;
  return <PendingCards count={pending.count} mode="append" />;
}

function PendingCards({ count, mode }: { count: number; mode: "new" | "append" }) {
  const t = useTranslations("loading");
  return (
    <section className={styles.pending} aria-busy="true">
      <p className={styles.status} role="status">
        <span className={styles.spinner} aria-hidden="true" />
        {mode === "new" ? t("new") : t("append")}
      </p>
      <ul className={styles.grid} aria-hidden="true">
        {Array.from({ length: count }, (_, i) => (
          <li key={i} className={styles.card} style={{ "--i": i } as React.CSSProperties}>
            <span className={`${styles.bar} ${styles.term}`} />
            <span className={`${styles.bar} ${styles.translit}`} />
            <span className={`${styles.bar} ${styles.translation}`} />
          </li>
        ))}
      </ul>
    </section>
  );
}
