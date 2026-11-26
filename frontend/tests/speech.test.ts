import { describe, expect, it } from "vitest";

import { findVoice } from "@/lib/speech";

const voices = [{ lang: "en-US" }, { lang: "en-GB" }, { lang: "de_DE" }, { lang: "nb-NO" }];

describe("findVoice", () => {
  it("prefers the exact regional variant", () => {
    expect(findVoice(voices, "en-GB")).toBe(voices[1]);
  });
  it("normalizes underscores", () => {
    expect(findVoice(voices, "de-DE")).toBe(voices[2]);
  });
  it("falls back to the same language", () => {
    expect(findVoice(voices, "de-AT")).toBe(voices[2]);
  });
  it("treats Norwegian no/nb as one language", () => {
    expect(findVoice([{ lang: "no-NO" }], "nb-NO")).toEqual({ lang: "no-NO" });
  });
  it("returns undefined without a matching voice", () => {
    expect(findVoice(voices, "el-GR")).toBeUndefined();
  });
});
