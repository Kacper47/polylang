import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { getFormatter, getTranslations } from "next-intl/server";

import { Flag } from "@/components/Flag";
import { AppendPlaceholder, ResultArea } from "@/components/Generation";
import { Generator } from "@/components/Generator";
import { RecentSets } from "@/components/RecentSets";
import { AddMore, SetActions } from "@/components/SetActions";
import { WordList } from "@/components/WordList";
import { getLanguages, getMeta, getSet } from "@/lib/server-api";

import styles from "../../page.module.css";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations();
  const set = await getSet((await params).id);
  if (!set) return { title: t("meta.notFoundTitle") };
  return { title: t("meta.setTitle", { context: set.demo ? t("demo.setTitle") : set.context }) };
}

/** Server-rendered from the database on every request: anyone with the link sees the same set. */
export default async function SetPage({ params }: Props) {
  const { id } = await params;
  const [set, languages, meta] = await Promise.all([getSet(id), getLanguages(), getMeta()]);
  if (!set) notFound();

  const t = await getTranslations();
  const format = await getFormatter();
  const learn = languages.find((l) => l.code === set.learn_language)!;
  const translation = languages.find((l) => l.code === set.translation_language)!;
  const count = set.words.length;

  return (
    <main className={styles.page}>
      <div className={styles.workspace} data-variant="set">
        <div className={styles.content}>
          <ResultArea>
            <header className={styles.setHeader}>
              <p className={styles.pair}>
                <Flag code={learn.flag} />
                {t("result.pair", {
                  learn: t(`languages.${learn.code}`),
                  translation: t(`languages.${translation.code}`),
                })}
                <Flag code={translation.flag} />
              </p>
              <h1 className={styles.setTitle}>{set.demo ? t("demo.setTitle") : set.context}</h1>
              <ul className={styles.badges}>
                <li className={styles.badge}>
                  {set.kind === "phrases"
                    ? t("result.phraseCount", { count })
                    : t("result.wordCount", { count })}
                </li>
                <li className={styles.badge}>
                  {format.dateTime(new Date(set.created_at), { dateStyle: "long" })}
                </li>
              </ul>
              {set.demo && <p className={styles.demoNote}>{t("demo.setNotice")}</p>}
            </header>
            <SetActions />
            <WordList words={set.words} learn={learn} translation={translation} />
            <AppendPlaceholder />
            <AddMore set={set} max={meta.set_max_words} />
            <RecentSets languages={languages} currentId={set.id} />
          </ResultArea>
        </div>
        <aside className={styles.panel}>
          <Generator
            key={`${set.id}-${count}`}
            languages={languages}
            meta={meta}
            current={{
              id: set.id,
              learn_language: set.learn_language,
              translation_language: set.translation_language,
              context: set.context,
              kind: set.kind,
              wordCount: count,
            }}
          />
        </aside>
      </div>
    </main>
  );
}
