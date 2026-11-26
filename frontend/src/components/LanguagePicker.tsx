"use client";

import { useTranslations } from "next-intl";
import { useEffect, useId, useMemo, useRef, useState } from "react";

import type { LanguageCode, LanguageOut } from "@/lib/api";

import { Flag } from "./Flag";
import styles from "./LanguagePicker.module.css";

type Props = {
  label: string;
  /** Rendered on the right side of the label row (e.g. the swap button). */
  labelAction?: React.ReactNode;
  value: LanguageCode;
  languages: LanguageOut[];
  onChange: (code: LanguageCode) => void;
};

/** Accent- and case-insensitive search: "nie" finds "niemiecki", "espanol" finds "español". */
const fold = (text: string) =>
  text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();

/** A combobox with search (WAI-ARIA pattern): a button opens a search field and a listbox. */
export function LanguagePicker({ label, labelAction, value, languages, onChange }: Props) {
  const t = useTranslations();
  const id = useId();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

  const name = (code: LanguageCode) => t(`languages.${code}`);
  const selected = languages.find((l) => l.code === value);

  const options = useMemo(() => {
    const q = fold(query.trim());
    return languages
      .map((l) => ({ ...l, label: t(`languages.${l.code}`) }))
      .filter((l) => !q || fold(l.label).includes(q) || l.code.toLowerCase().startsWith(q));
  }, [languages, query, t]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", onPointerDown);
    return () => document.removeEventListener("pointerdown", onPointerDown);
  }, [open]);

  useEffect(() => {
    listRef.current?.querySelector(`[data-index="${active}"]`)?.scrollIntoView({ block: "nearest" });
  }, [active]);

  function openList() {
    setQuery("");
    setActive(
      Math.max(
        0,
        languages.findIndex((l) => l.code === value),
      ),
    );
    setOpen(true);
  }

  function choose(code: LanguageCode) {
    onChange(code);
    setOpen(false);
    buttonRef.current?.focus();
  }

  function onKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((i) => Math.min(i + 1, options.length - 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive((i) => Math.max(i - 1, 0));
    } else if (event.key === "Home") {
      event.preventDefault();
      setActive(0);
    } else if (event.key === "End") {
      event.preventDefault();
      setActive(options.length - 1);
    } else if (event.key === "Enter") {
      event.preventDefault();
      if (options[active]) choose(options[active].code);
    } else if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
      buttonRef.current?.focus();
    } else if (event.key === "Tab") {
      setOpen(false);
    }
  }

  const listId = `${id}-list`;
  const labelId = `${id}-label`;

  return (
    <div className={styles.root} ref={rootRef}>
      <div className={styles.labelRow}>
        <span className={styles.label} id={labelId}>
          {label}
        </span>
        {labelAction}
      </div>
      <button
        ref={buttonRef}
        type="button"
        className={styles.trigger}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-labelledby={`${labelId} ${id}-value`}
        onClick={() => (open ? setOpen(false) : openList())}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown" && !open) {
            e.preventDefault();
            openList();
          }
        }}
      >
        {selected && <Flag code={selected.flag} />}
        <span id={`${id}-value`} className={styles.value}>
          {name(value)}
        </span>
        <svg className={styles.chevron} viewBox="0 0 20 20" aria-hidden="true">
          <path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" strokeWidth="1.8" />
        </svg>
      </button>

      {open && (
        <div className={styles.popover}>
          <input
            autoFocus
            className={styles.search}
            type="text"
            role="combobox"
            aria-label={t("form.search")}
            aria-expanded="true"
            aria-controls={listId}
            aria-activedescendant={options[active] ? `${id}-opt-${options[active].code}` : undefined}
            aria-autocomplete="list"
            placeholder={t("form.search")}
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActive(0);
            }}
            onKeyDown={onKeyDown}
          />
          <ul className={styles.list} id={listId} role="listbox" aria-labelledby={labelId} ref={listRef}>
            {options.length === 0 && <li className={styles.empty}>{t("form.noResults")}</li>}
            {options.map((option, index) => (
              <li
                key={option.code}
                id={`${id}-opt-${option.code}`}
                data-index={index}
                role="option"
                aria-selected={option.code === value}
                data-active={index === active || undefined}
                className={styles.option}
                onPointerMove={() => setActive(index)}
                onClick={() => choose(option.code)}
              >
                <Flag code={option.flag} />
                <span>{option.label}</span>
                {option.code === value && (
                  <svg className={styles.check} viewBox="0 0 20 20" aria-hidden="true">
                    <path d="M4.5 10.5l3.5 3.5 7.5-8" fill="none" stroke="currentColor" strokeWidth="2" />
                  </svg>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
