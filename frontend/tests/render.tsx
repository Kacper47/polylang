import { render } from "@testing-library/react";
import { NextIntlClientProvider } from "next-intl";

import en from "../messages/en.json";
import pl from "../messages/pl.json";

export function renderWithIntl(ui: React.ReactElement, locale: "pl" | "en" = "pl") {
  return render(
    <NextIntlClientProvider locale={locale} messages={locale === "pl" ? pl : en} timeZone="Europe/Warsaw">
      {ui}
    </NextIntlClientProvider>,
  );
}

export const LANGUAGES = [
  { code: "pl", flag: "pl", tts: "pl-PL", script: "latin", enabled: true },
  { code: "en-GB", flag: "gb", tts: "en-GB", script: "latin", enabled: true },
  { code: "en-US", flag: "us", tts: "en-US", script: "latin", enabled: true },
  { code: "de", flag: "de", tts: "de-DE", script: "latin", enabled: true },
  { code: "ru", flag: "ru", tts: "ru-RU", script: "cyrillic", enabled: true },
  { code: "el", flag: "gr", tts: "el-GR", script: "greek", enabled: false },
] as const;
