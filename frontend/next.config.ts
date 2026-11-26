import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

// The rewrite target is baked into the build output, so in Docker it is passed as a build argument.
const apiUrl = process.env.API_INTERNAL_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  devIndicators: false,
  // The default is 30 s. A generation can take longer (retry + top-up, LLM_TIMEOUT_SECONDS each),
  // and the proxy must not cut the connection before the backend answers with its own error code.
  experimental: { proxyTimeout: 150_000 },
  async rewrites() {
    // The browser calls /api/* on the same origin (no CORS); Next.js proxies it to FastAPI.
    return [{ source: "/api/:path*", destination: `${apiUrl}/api/:path*` }];
  },
};

export default createNextIntlPlugin("./src/i18n/request.ts")(nextConfig);
