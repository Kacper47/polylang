"use client";

import { useTranslations } from "next-intl";

import type { ApiError } from "@/lib/api";

import styles from "./ErrorAlert.module.css";

/** Translates a backend error code; offers a retry unless retrying cannot help right now. */
export function ErrorAlert({ error, onRetry }: { error: ApiError; onRetry?: () => void }) {
  const t = useTranslations("errors");
  const minutes = Math.max(1, Math.ceil((error.retryAfterSeconds ?? 60) / 60));
  const canRetry =
    onRetry && !["RATE_LIMITED", "DAILY_LIMIT_REACHED", "VALIDATION_ERROR"].includes(error.code);

  return (
    <div className={styles.alert} role="alert">
      <svg viewBox="0 0 24 24" aria-hidden="true" className={styles.icon}>
        <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="2" />
        <path d="M12 7v6M12 16.5v.5" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
      </svg>
      <p>{error.code === "RATE_LIMITED" ? t("RATE_LIMITED", { minutes }) : t(error.code)}</p>
      {canRetry && (
        <button type="button" className={styles.retry} onClick={onRetry}>
          {t("retry")}
        </button>
      )}
    </div>
  );
}
