import type { Metadata } from "next";
import { Literata, Manrope } from "next/font/google";
import Link from "next/link";
import { NextIntlClientProvider } from "next-intl";
import { getLocale, getTranslations } from "next-intl/server";

import { GenerationProvider } from "@/components/Generation";
import { LocaleSwitcher } from "@/components/LocaleSwitcher";
import { getMeta } from "@/lib/server-api";

import "./globals.css";
import styles from "./layout.module.css";

// Both fonts cover Latin Extended, Cyrillic and Greek, so every supported language renders consistently.
const display = Literata({
  subsets: ["latin", "latin-ext", "cyrillic", "greek"],
  variable: "--font-display-face",
  display: "swap",
});
const body = Manrope({
  subsets: ["latin", "latin-ext", "cyrillic", "greek"],
  variable: "--font-body-face",
  display: "swap",
});

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("meta");
  return { title: t("title"), description: t("description") };
}

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const locale = await getLocale();
  const t = await getTranslations();
  // The layout stays mounted between pages, so the chosen count survives navigation.
  const meta = await getMeta().catch(() => null);

  return (
    <html lang={locale} className={`${display.variable} ${body.variable}`}>
      <body>
        <NextIntlClientProvider>
          <header className={styles.header}>
            <Link href="/" className={styles.logo} aria-label={t("header.home")}>
              <span className={styles.mark} aria-hidden="true">
                P
              </span>
              PolyLang
            </Link>
            <LocaleSwitcher />
          </header>
          <GenerationProvider initialCount={meta?.count_default ?? 10}>{children}</GenerationProvider>
          <footer className={styles.footer}>{t("footer.text")}</footer>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
