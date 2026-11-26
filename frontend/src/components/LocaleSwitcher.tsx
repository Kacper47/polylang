"use client";

import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { useTransition } from "react";

import { type Locale, locales, saveLocaleCookie } from "@/i18n/config";

import styles from "./LocaleSwitcher.module.css";

/** Stores the choice in a cookie and re-renders server components in the new language. */
export function LocaleSwitcher() {
  const t = useTranslations("header");
  const current = useLocale();
  const router = useRouter();
  const [pending, startTransition] = useTransition();

  function choose(locale: Locale) {
    if (locale === current) return;
    saveLocaleCookie(locale);
    startTransition(() => router.refresh());
  }

  return (
    <div className={styles.switcher} role="group" aria-label={t("interfaceLanguage")} aria-busy={pending}>
      {locales.map((locale) => (
        <button
          key={locale}
          type="button"
          lang={locale}
          className={styles.option}
          aria-pressed={locale === current}
          onClick={() => choose(locale)}
        >
          {locale.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
