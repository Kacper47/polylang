"use client";

import { useTranslations } from "next-intl";

import type { LanguageCode, LanguageOut, WordOut } from "@/lib/api";
import { type SpeechState, findVoice, speak, useSpeech } from "@/lib/speech";

import styles from "./WordList.module.css";

type Props = {
  words: WordOut[];
  learn: LanguageOut;
  translation: LanguageOut;
};

export function WordList({ words, learn, translation }: Props) {
  const speech = useSpeech();
  return (
    <ol className={styles.list}>
      {words.map((word, index) => (
        <li key={word.position} className={styles.card} style={{ "--i": index } as React.CSSProperties}>
          <span className={styles.number} aria-hidden="true">
            {String(word.position).padStart(2, "0")}
          </span>
          <div className={styles.main}>
            <div className={styles.termRow}>
              <p className={styles.term} lang={learn.tts}>
                {word.term}
              </p>
              <SpeakButton speech={speech} text={word.term} language={learn} variant="term" />
            </div>
            {word.transliteration && <p className={styles.translit}>{word.transliteration}</p>}
          </div>
          <div className={styles.translationRow}>
            <p className={styles.translation} lang={translation.tts}>
              {word.translation}
            </p>
            <SpeakButton
              speech={speech}
              text={word.translation}
              language={translation}
              variant="translation"
            />
          </div>
        </li>
      ))}
    </ol>
  );
}

type SpeakProps = {
  speech: SpeechState;
  text: string;
  language: LanguageOut;
  variant: "term" | "translation";
};

/** Disabled with an explanation when the browser has no voice for the language. */
export function SpeakButton({ speech, text, language, variant }: SpeakProps) {
  const t = useTranslations();
  const voice = speech.status === "ready" ? findVoice(speech.voices, language.tts) : undefined;
  const languageName = t(`languages.${language.code as LanguageCode}`);

  let reason: string | undefined;
  if (speech.status === "unsupported") reason = t("result.noSpeech");
  else if (speech.status === "ready" && !voice) reason = t("result.noVoice", { language: languageName });

  const label =
    variant === "term" ? t("result.listenTerm", { text }) : t("result.listenTranslation", { text });

  return (
    <button
      type="button"
      className={`${styles.speak} ${variant === "term" ? styles.speakTerm : ""}`}
      aria-label={reason ? `${label}. ${reason}` : label}
      title={reason ?? label}
      disabled={!voice}
      onClick={() => voice && speak(text, language.tts, voice)}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5H4z" fill="currentColor" />
        <path
          d="M15.5 8.5a5 5 0 010 7M18 6a8.5 8.5 0 010 12"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
        />
      </svg>
    </button>
  );
}
