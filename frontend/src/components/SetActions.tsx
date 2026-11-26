"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import type { SetOut } from "@/lib/api";

import { ErrorAlert } from "./ErrorAlert";
import { useGeneration } from "./Generation";
import styles from "./SetActions.module.css";

export function SetActions() {
  const t = useTranslations("result");
  const [copy, setCopy] = useState<"idle" | "copied" | "failed">("idle");

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopy("copied");
    } catch {
      setCopy("failed");
    }
    window.setTimeout(() => setCopy("idle"), 2500);
  }

  return (
    <div className={styles.actions}>
      <button type="button" className={styles.secondary} onClick={copyLink}>
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M10 14a4.5 4.5 0 006.4 0l3-3a4.5 4.5 0 00-6.4-6.4l-1 1M14 10a4.5 4.5 0 00-6.4 0l-3 3a4.5 4.5 0 006.4 6.4l1-1"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
          />
        </svg>
        {t("copyLink")}
      </button>
      <span className={styles.status} role="status">
        {copy === "copied" && t("copied")}
        {copy === "failed" && t("copyFailed")}
      </span>
    </div>
  );
}

/** "Add 10 more" under the word list; the number follows the form's slider. */
export function AddMore({ set, max }: { set: SetOut; max: number }) {
  const t = useTranslations("result");
  const { count, append, busy, error, errorSource, retry } = useGeneration();
  const room = max - set.words.length;
  const n = Math.min(count, room);

  return (
    <div className={styles.addMoreWrap}>
      <div className={styles.addMore}>
        {room > 0 ? (
          <button
            type="button"
            className={styles.addButton}
            disabled={busy}
            onClick={() => append(set.id, n, "content")}
          >
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
            </svg>
            {set.kind === "phrases" ? t("addPhrases", { count: n }) : t("addWords", { count: n })}
          </button>
        ) : (
          <p className={styles.full}>{t("full", { max })}</p>
        )}
        <span className={styles.progress}>{t("progress", { current: set.words.length, max })}</span>
      </div>
      {error && errorSource === "content" && <ErrorAlert error={error} onRetry={retry} />}
    </div>
  );
}
