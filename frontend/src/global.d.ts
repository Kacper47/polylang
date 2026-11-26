import type { locales } from "@/i18n/config";

import type messages from "../messages/pl.json";

// Type-safe translation keys: t("form.submitt") is a compile error.
declare module "next-intl" {
  interface AppConfig {
    Locale: (typeof locales)[number];
    Messages: typeof messages;
  }
}
