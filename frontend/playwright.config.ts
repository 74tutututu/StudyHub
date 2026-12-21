import { defineConfig } from "@playwright/test";

const offline = process.env.STUDYHUB_E2E === "offline";
const port = offline ? 5173 : 5174;
const baseURL = "http://localhost:" + port;
export default defineConfig({
  testDir: "./tests",
  testMatch: offline ? "**/*.offline.spec.ts" : "**/*.mock.spec.ts",
  timeout: process.env.STUDYHUB_CAPTURE === "1" ? 120000 : 60000,
  expect: { timeout: 10000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL,
    channel: process.env.PW_CHANNEL || undefined,
    viewport: { width: 1360, height: 900 },
  },
  webServer: {
    command: offline
      ? "npm run dev -- --port 5173 --strictPort"
      : "npm run dev:mock",
    url: baseURL,
    reuseExistingServer: !process.env.CI,
  },
});
