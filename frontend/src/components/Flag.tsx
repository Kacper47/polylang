import styles from "./Flag.module.css";

/** Decorative flag from flagcdn.com; the language name next to it carries the meaning. */
export function Flag({ code, size = "md" }: { code: string; size?: "md" | "lg" }) {
  return (
    // A tiny SVG from a CDN: next/image optimisation would not help here.
    // eslint-disable-next-line @next/next/no-img-element
    <img
      className={`${styles.flag} ${styles[size]}`}
      src={`https://flagcdn.com/${code}.svg`}
      alt=""
      loading="lazy"
      decoding="async"
    />
  );
}
