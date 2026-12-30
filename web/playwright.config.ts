import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "e2e",
  timeout: 40_000,
  workers: 1, // the tests share one school day
  forbidOnly: !!process.env.CI,
  use: { baseURL: "http://localhost:8020", channel: "chrome", trace: "retain-on-failure" },
  webServer: { command: "../scripts/e2e-server.sh", url: "http://localhost:8020/health", gracefulShutdown: { signal: "SIGINT", timeout: 5000 } },
});
