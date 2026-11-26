"use client";

import { useLocale, useTranslations } from "next-intl";
import { useId, useState } from "react";

import type { GenerateRequest, Kind, LanguageCode, LanguageOut, MetaOut } from "@/lib/api";

import { ErrorAlert } from "./ErrorAlert";
import { useGeneration } from "./Generation";
import styles from "./Generator.module.css";
import { LanguagePicker } from "./LanguagePicker";

const EXAMPLES = [
  "restaurant",
  "airport",
  "doctor",
  "job",
  "shopping",
  "hotel",
  "smallTalk",
  "football",
] as const;

/** The set shown on /zestaw/{id}: with unchanged settings the form adds words to it. */
export type CurrentSet = {
  id: string;
  learn_language: LanguageCode;
  translation_language: LanguageCode;
  context: string;
  kind: Kind;
  wordCount: number;
};

type Props = {
  languages: LanguageOut[];
  meta: MetaOut;
  current?: CurrentSet;
};

const baseOf = (code: string) => code.split("-")[0];

/** Default pair: translate into the interface language, learn a popular one. */
function defaults(locale: string): { learn: LanguageCode; translation: LanguageCode } {
  return locale === "pl" ? { learn: "en-GB", translation: "pl" } : { learn: "es", translation: "en-GB" };
}

export function Generator({ languages, meta, current }: Props) {
  const t = useTranslations();
  const locale = useLocale();
  const id = useId();
  const fallback = defaults(locale);
  const offered = languages.filter((l) => l.enabled);
  const isOffered = (code?: LanguageCode) => offered.some((l) => l.code === code);

  const [learn, setLearn] = useState<LanguageCode>(
    current && isOffered(current.learn_language) ? current.learn_language : fallback.learn,
  );
  const [translation, setTranslation] = useState<LanguageCode>(
    current && isOffered(current.translation_language) ? current.translation_language : fallback.translation,
  );
  const [context, setContext] = useState(current?.context ?? "");
  const [kind, setKind] = useState<Kind>(current?.kind ?? "words");
  const [contextError, setContextError] = useState(false);
  const { count, setCount, generate, append, retry, busy, error, errorSource } = useGeneration();

  // Same settings as the set on screen and room left: the button adds words to it.
  const room = current ? meta.set_max_words - current.wordCount : 0;
  const appending =
    current !== undefined &&
    room > 0 &&
    learn === current.learn_language &&
    translation === current.translation_language &&
    context.trim() === current.context &&
    kind === current.kind;
  const appendCount = Math.min(count, room);

  // Two variants of one language (en-GB/en-US) are not a pair: picking one swaps the sides.
  function changeLearn(code: LanguageCode) {
    if (baseOf(code) === baseOf(translation)) setTranslation(learn);
    setLearn(code);
  }
  function changeTranslation(code: LanguageCode) {
    if (baseOf(code) === baseOf(learn)) setLearn(translation);
    setTranslation(code);
  }

  function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (appending) {
      append(current.id, appendCount, "form");
      return;
    }
    const trimmed = context.trim();
    if (trimmed.length < 2) {
      setContextError(true);
      document.getElementById(`${id}-context`)?.focus();
      return;
    }
    const body: GenerateRequest = {
      learn_language: learn,
      translation_language: translation,
      context: trimmed,
      kind,
      count,
    };
    generate(body, "form");
  }

  let submitLabel = t("form.submit");
  if (busy) submitLabel = t("form.submitting");
  else if (appending) submitLabel = t("form.addMore", { count: appendCount });

  return (
    <form className={styles.form} onSubmit={onSubmit} noValidate aria-busy={busy}>
      <h2 className={styles.heading}>{t("form.heading")}</h2>

      <div className={styles.pair}>
        <LanguagePicker
          label={t("form.learnLanguage")}
          value={learn}
          languages={offered}
          onChange={changeLearn}
        />
        <LanguagePicker
          label={t("form.translationLanguage")}
          labelAction={
            <button
              type="button"
              className={styles.swap}
              onClick={() => {
                setLearn(translation);
                setTranslation(learn);
              }}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path
                  d="M7 7h11l-3.5-3.5M17 17H6l3.5 3.5"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              {t("form.swap")}
            </button>
          }
          value={translation}
          languages={offered}
          onChange={changeTranslation}
        />
      </div>

      <div className={styles.field}>
        <label htmlFor={`${id}-context`} className={styles.label}>
          {t("form.context")}
        </label>
        <input
          id={`${id}-context`}
          className={styles.input}
          type="text"
          value={context}
          maxLength={meta.context_max_length}
          placeholder={t("form.contextPlaceholder")}
          aria-invalid={contextError || undefined}
          aria-describedby={`${id}-context-hint`}
          onChange={(e) => {
            setContext(e.target.value);
            setContextError(false);
          }}
        />
        <div className={styles.hintRow} id={`${id}-context-hint`}>
          {contextError ? <span className={styles.fieldError}>{t("errors.contextTooShort")}</span> : <span />}
          <span>{t("form.contextHint", { count: context.length, max: meta.context_max_length })}</span>
        </div>
        <div className={styles.examples} role="group" aria-label={t("form.examples")}>
          {EXAMPLES.map((key) => (
            <button
              key={key}
              type="button"
              className={styles.chip}
              aria-pressed={context === t(`examples.${key}`)}
              onClick={() => {
                setContext(t(`examples.${key}`));
                setContextError(false);
              }}
            >
              {t(`examples.${key}`)}
            </button>
          ))}
        </div>
      </div>

      <fieldset className={styles.field}>
        <legend className={styles.label}>{t("form.kind")}</legend>
        <div className={styles.segmented}>
          {(
            [
              ["words", t("form.kindWords")],
              ["phrases", t("form.kindPhrases")],
            ] as const
          ).map(([value, label]) => (
            <label key={value} className={styles.segment}>
              <input
                type="radio"
                name={`${id}-kind`}
                value={value}
                checked={kind === value}
                onChange={() => setKind(value)}
              />
              <span>{label}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <div className={styles.field}>
        <div className={styles.countRow}>
          <label htmlFor={`${id}-count`} className={styles.label}>
            {t("form.count")}
          </label>
          <output htmlFor={`${id}-count`} className={styles.countValue}>
            {count}
          </output>
        </div>
        <input
          id={`${id}-count`}
          className={styles.range}
          type="range"
          min={meta.count_min}
          max={meta.count_max}
          value={count}
          onChange={(e) => setCount(Number(e.target.value))}
          style={
            {
              "--fill": `${((count - meta.count_min) / (meta.count_max - meta.count_min)) * 100}%`,
            } as React.CSSProperties
          }
        />
      </div>

      <button type="submit" className={styles.submit} disabled={busy}>
        {busy && <span className={styles.spinner} aria-hidden="true" />}
        {submitLabel}
      </button>
      {appending && !busy && <p className={styles.appendHint}>{t("form.addMoreHint")}</p>}

      <div aria-live="polite">
        {error && errorSource === "form" && <ErrorAlert error={error} onRetry={retry} />}
      </div>

      {meta.demo_mode && (
        <p className={styles.demo}>
          <strong>{t("demo.label")}</strong> {t("demo.notice")}
        </p>
      )}
    </form>
  );
}
