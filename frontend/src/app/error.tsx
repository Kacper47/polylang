"use client";

import { useTranslations } from "next-intl";

import styles from "./page.module.css";

/** Shown when a server component fails, e.g. the API is unreachable. */
export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  const t = useTranslations("errors");
  return (
    <main className={`${styles.page} ${styles.message}`}>
      <h1 className={styles.messageTitle}>{t("pageTitle")}</h1>
      <p className={styles.messageText}>{t("pageText")}</p>
      <button type="button" className={styles.button} onClick={reset}>
        {t("retry")}
      </button>
    </main>
  );
}
