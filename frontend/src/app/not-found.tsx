import Link from "next/link";
import { getTranslations } from "next-intl/server";

import styles from "./page.module.css";

export default async function NotFound() {
  const t = await getTranslations("notFound");
  return (
    <main className={`${styles.page} ${styles.message}`}>
      <p aria-hidden="true" style={{ fontSize: "3rem", margin: 0 }}>
        🧭
      </p>
      <h1 className={styles.messageTitle}>{t("title")}</h1>
      <p className={styles.messageText}>{t("text")}</p>
      <Link href="/" className={styles.button}>
        {t("back")}
      </Link>
    </main>
  );
}
