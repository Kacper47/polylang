import { describe, expect, it } from "vitest";

import { errorCodeValues, languageCodeValues } from "@/lib/api-types";

import en from "../messages/en.json";
import pl from "../messages/pl.json";

function keys(obj: object, prefix = ""): string[] {
  return Object.entries(obj).flatMap(([key, value]) =>
    typeof value === "object" && value !== null ? keys(value, `${prefix}${key}.`) : [`${prefix}${key}`],
  );
}

describe("translations", () => {
  it("pl and en have exactly the same keys", () => {
    expect(keys(en).sort()).toEqual(keys(pl).sort());
  });

  it("no translation is empty", () => {
    for (const messages of [pl, en]) {
      for (const key of keys(messages)) {
        const value = key.split(".").reduce<unknown>((o, k) => (o as Record<string, unknown>)[k], messages);
        expect(value, key).not.toBe("");
      }
    }
  });

  it("every language from the backend list has a name", () => {
    expect(Object.keys(pl.languages).sort()).toEqual([...languageCodeValues].sort());
  });

  it("every backend error code has a message", () => {
    for (const code of errorCodeValues) expect(pl.errors).toHaveProperty(code);
  });
});
