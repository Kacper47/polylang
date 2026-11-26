import { describe, expect, it } from "vitest";

import { pickLocale } from "@/i18n/config";

describe("pickLocale", () => {
  it.each([
    [undefined, "pl-PL,pl;q=0.9,en;q=0.8", "pl"],
    [undefined, "de-DE,en-GB;q=0.8,pl;q=0.5", "en"],
    [undefined, "de-DE,pl;q=0.9,en;q=0.5", "pl"],
    [undefined, "fr-FR", "en"],
    [undefined, null, "en"],
    ["pl", "en-US", "pl"],
    ["en", "pl-PL", "en"],
    ["xx", "pl", "pl"],
  ])("cookie %s, Accept-Language %s -> %s", (cookie, header, expected) => {
    expect(pickLocale(cookie, header)).toBe(expected);
  });
});
