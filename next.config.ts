import type { NextConfig } from "next";
import packageJson from "./package.json";

const version = process.env.NEXT_PUBLIC_APP_VERSION ?? packageJson.version;

const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const commit =
  process.env.NEXT_PUBLIC_BUILD_COMMIT ??
  process.env.VERCEL_GIT_COMMIT_SHA?.slice(0, 7) ??
  "local";

const config: NextConfig = {
  basePath,
  allowedDevOrigins: ["172.16.250.10",
    "pins-graham-closer-discipline.trycloudflare.com",
    "localhost:3001/"],
  env: {
    NEXT_PUBLIC_APP_VERSION: version,
    NEXT_PUBLIC_BUILD_COMMIT: commit,
  },
  async headers() {

    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Permissions-Policy", value: "camera=(self), microphone=()" },
        ],
      },
    ];
  },
};
export default config;
