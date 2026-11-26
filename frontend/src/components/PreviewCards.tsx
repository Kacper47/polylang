import { getTranslations } from "next-intl/server";

import { Flag } from "./Flag";
import styles from "./PreviewCards.module.css";

// Sample terms are data in the learned languages; their translations come from the message files.
const SAMPLES = [
  { flag: "it", lang: "it-IT", term: "una tazza di caffè", key: "example1" },
  { flag: "es", lang: "es-ES", term: "la cuenta", key: "example2" },
  { flag: "gr", lang: "el-GR", term: "καλή όρεξη!", translit: "kalí órexi!", key: "example3" },
] as const;

/** Decorative preview of word cards shown before the first generation. */
export async function PreviewCards() {
  const t = await getTranslations("preview");
  return (
    <section className={styles.preview} aria-labelledby="preview-heading">
      <h2 id="preview-heading" className={styles.heading}>
        {t("heading")}
      </h2>
      <ul className={styles.cards}>
        {SAMPLES.map((sample, i) => (
          <li key={sample.key} className={styles.card} style={{ "--i": i } as React.CSSProperties}>
            <Flag code={sample.flag} />
            <p className={styles.term} lang={sample.lang}>
              {sample.term}
            </p>
            {"translit" in sample && <p className={styles.translit}>{sample.translit}</p>}
            <p className={styles.translation}>{t(sample.key)}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
