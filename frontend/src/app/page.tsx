import { getTranslations } from "next-intl/server";

import { FlagRibbon } from "@/components/FlagRibbon";
import { ResultArea } from "@/components/Generation";
import { Generator } from "@/components/Generator";
import { PreviewCards } from "@/components/PreviewCards";
import { RecentSets } from "@/components/RecentSets";
import { getLanguages, getMeta } from "@/lib/server-api";

import styles from "./page.module.css";

export default async function HomePage() {
  const t = await getTranslations();
  const [languages, meta] = await Promise.all([getLanguages(), getMeta()]);

  return (
    <main className={styles.page}>
      <section className={styles.hero}>
        <p className={styles.eyebrow}>{t("hero.eyebrow")}</p>
        <h1 className={styles.title}>{t("hero.title")}</h1>
        <p className={styles.lead}>{t("hero.lead")}</p>
        <div className={styles.ribbon}>
          <FlagRibbon languages={languages.filter((l) => l.enabled)} />
        </div>
      </section>

      <div className={styles.workspace}>
        <aside className={styles.panel}>
          <Generator languages={languages} meta={meta} />
        </aside>
        <div className={styles.content}>
          <ResultArea>
            <PreviewCards />
            <section aria-labelledby="steps-heading">
              <h2 id="steps-heading" className={styles.stepsHeading}>
                {t("steps.heading")}
              </h2>
              <ol className={styles.steps}>
                <li className={styles.step}>{t("steps.pick")}</li>
                <li className={styles.step}>{t("steps.describe")}</li>
                <li className={styles.step}>{t("steps.learn")}</li>
              </ol>
            </section>
            <RecentSets languages={languages} />
          </ResultArea>
        </div>
      </div>
    </main>
  );
}
