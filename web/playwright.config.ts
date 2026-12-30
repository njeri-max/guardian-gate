import { defineConfig } from "@playwright/test";

// LIVE_URL tries the visitor stories on the real site instead of a local one.
const live = process.env.LIVE_URL;

export default defineConfig({
  testDir: "e2e",
  testMatch: live ? ["demo.spec.ts", "owl.spec.ts"] : "*.spec.ts",
  timeout: 40_000,
  workers: 1, // the tests share one school day
  forbidOnly: !!process.env.CI,
  use: { baseURL: live ?? "http://localhost:8020", channel: "chrome", trace: "retain-on-failure" },
  webServer: live ? undefined : { command: "../scripts/e2e-server.sh", url: "http://localhost:8020/health", gracefulShutdown: { signal: "SIGINT", timeout: 5000 } },
});
