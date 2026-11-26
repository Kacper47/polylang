"use client";

import Link from "next/link";
import { useFormatter, useTranslations } from "next-intl";

import type { LanguageOut } from "@/lib/api";
import { clearRecent, useRecentSets } from "@/lib/recent";

import { Flag } from "./Flag";
import styles from "./RecentSets.module.css";

export function RecentSets({ languages, currentId }: { languages: LanguageOut[]; currentId?: string }) {
  const t = useTranslations();
  const format = useFormatter();
  const items = useRecentSets();
  const flagOf = (code?: string) => languages.find((l) => l.code === code)?.flag;
  // "2 hours ago" for today's sets, a plain date for older ones.
  const when = (iso: string) => {
    const date = new Date(iso);
    return date.toDateString() === new Date().toDateString()
      ? format.relativeTime(date)
      : format.dateTime(date, { day: "numeric", month: "short", year: "numeric" });
  };

  if (items === null) return null;

  return (
    <section className={styles.recent} aria-labelledby="recent-heading">
      <div className={styles.head}>
        <h2 id="recent-heading" className={styles.heading}>
          {t("recent.heading")}
        </h2>
        {items.length > 0 && (
          <button type="button" className={styles.clear} onClick={clearRecent}>
            {t("recent.clear")}
          </button>
        )}
      </div>
      {items.length === 0 ? (
        <p className={styles.empty}>{t("recent.empty")}</p>
      ) : (
        <ul className={styles.list}>
          {items.map((item) => {
            const learnFlag = flagOf(item.learn);
            const translationFlag = flagOf(item.translation);
            return (
              <li key={item.id}>
                <Link
                  href={`/zestaw/${item.id}`}
                  className={styles.link}
                  aria-current={item.id === currentId ? "page" : undefined}
                >
                  {learnFlag && translationFlag && (
                    <span className={styles.pair}>
                      <Flag code={learnFlag} />
                      <span aria-hidden="true">→</span>
                      <Flag code={translationFlag} />
                      <span className={styles.visuallyHidden}>
                        {t("result.pair", {
                          learn: t(`languages.${item.learn as "pl"}`),
                          translation: t(`languages.${item.translation as "pl"}`),
                        })}
                      </span>
                    </span>
                  )}
                  <span className={styles.text}>
                    <span className={styles.title}>{item.demo ? t("demo.setTitle") : item.title}</span>
                    <span className={styles.meta}>
                      {item.count !== undefined &&
                        (item.kind === "phrases"
                          ? t("result.phraseCount", { count: item.count })
                          : t("result.wordCount", { count: item.count }))}
                      {item.count !== undefined && " · "}
                      <time dateTime={item.createdAt}>{when(item.createdAt)}</time>
                    </span>
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
