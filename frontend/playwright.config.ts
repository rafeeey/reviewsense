import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  workers: 1,
  reporter: "list",
  timeout: 20000,
  use: {
    baseURL: process.env.APP_URL || "http://127.0.0.1:4173",
    channel: process.env.CI ? undefined : "chrome",
    viewport: { width: 1366, height: 900 },
  },
  webServer: process.env.APP_URL
    ? undefined
    : {
        command: "npm run dev -- --host 127.0.0.1 --port 4173 --strictPort",
        url: "http://127.0.0.1:4173",
        reuseExistingServer: false,
      },
});
