import { cookies, headers } from "next/headers";
import { getRequestConfig } from "next-intl/server";

import { LOCALE_COOKIE, pickLocale } from "./config";

// No locale in the URL: the choice lives in a cookie, so server-rendered pages
// (e.g. a shared /zestaw/{id} link) come out in the right language straight away.
export default getRequestConfig(async () => {
  const locale = pickLocale(
    (await cookies()).get(LOCALE_COOKIE)?.value,
    (await headers()).get("accept-language"),
  );
  // Dates are rendered on the server; the app targets Central Europe first.
  return {
    locale,
    timeZone: "Europe/Warsaw",
    messages: (await import(`../../messages/${locale}.json`)).default,
  };
});
