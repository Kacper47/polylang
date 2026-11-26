"use client";

import { useMemo, useSyncExternalStore } from "react";

export type SpeechState =
  { status: "loading" } | { status: "unsupported" } | { status: "ready"; voices: SpeechSynthesisVoice[] };

const ALIASES: Record<string, string> = { no: "nb" }; // Norwegian voices report "nb-NO" or "no-NO"

const normalize = (tag: string) => tag.replace("_", "-").toLowerCase();
const base = (tag: string) => {
  const b = normalize(tag).split("-")[0];
  return ALIASES[b] ?? b;
};

/** Exact match first (en-GB voice for en-GB), then any voice of the same language. */
export function findVoice<V extends { lang: string }>(voices: V[], tag: string): V | undefined {
  const wanted = normalize(tag);
  return voices.find((v) => normalize(v.lang) === wanted) ?? voices.find((v) => base(v.lang) === base(tag));
}

// Voices load asynchronously (the `voiceschanged` event), and some browsers never fire it
// when there are no voices at all, so after a short wait an empty list counts as final.
const LOADING = "\u0000loading";
const UNSUPPORTED = "\u0000unsupported";
let settled = false;

const supported = () => typeof window !== "undefined" && "speechSynthesis" in window;

function subscribe(onChange: () => void) {
  if (!supported()) return () => {};
  const synth = window.speechSynthesis;
  const settle = () => {
    settled = true;
    onChange();
  };
  synth.addEventListener("voiceschanged", settle);
  const timer = window.setTimeout(settle, 1500);
  return () => {
    synth.removeEventListener("voiceschanged", settle);
    window.clearTimeout(timer);
  };
}

/** A primitive snapshot (the list of voice languages) keeps useSyncExternalStore stable. */
function getSnapshot(): string {
  if (!supported()) return UNSUPPORTED;
  const langs = window.speechSynthesis.getVoices().map((v) => `${v.voiceURI}|${v.lang}`);
  return langs.length === 0 && !settled ? LOADING : langs.join("\n");
}

export function useSpeech(): SpeechState {
  const snapshot = useSyncExternalStore(subscribe, getSnapshot, () => LOADING);
  return useMemo<SpeechState>(() => {
    if (snapshot === LOADING) return { status: "loading" };
    if (snapshot === UNSUPPORTED) return { status: "unsupported" };
    return { status: "ready", voices: window.speechSynthesis.getVoices() };
  }, [snapshot]);
}

export function speak(text: string, tag: string, voice: SpeechSynthesisVoice) {
  const synth = window.speechSynthesis;
  synth.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = tag;
  utterance.voice = voice;
  utterance.rate = 0.9;
  synth.speak(utterance);
}
