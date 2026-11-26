import type { LanguageOut } from "@/lib/api";

import { Flag } from "./Flag";
import styles from "./FlagRibbon.module.css";

/** A slowly drifting row of all supported flags (decorative). */
export function FlagRibbon({ languages }: { languages: LanguageOut[] }) {
  const flags = [...new Set(languages.map((l) => l.flag))];
  return (
    <div className={styles.ribbon} aria-hidden="true">
      <div className={styles.track}>
        {[...flags, ...flags].map((flag, i) => (
          <span
            key={`${flag}-${i}`}
            className={styles.item}
            style={{ "--r": `${(i % 5) - 2}deg` } as React.CSSProperties}
          >
            <Flag code={flag} size="lg" />
          </span>
        ))}
      </div>
    </div>
  );
}
