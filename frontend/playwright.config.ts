import { defineConfig } from "@playwright/test";

const offline = process.env.STUDYHUB_E2E === "offline";
const site = process.env.STUDYHUB_E2E === "site";
function testOrigin() {
  const address = process.env.STUDYHUB_TEST_ORIGIN;
  if (
    !address ||
    !["offline", "live"].includes(process.env.STUDYHUB_EXPECT_MODE ?? "")
  )
    throw Error(
      "Site checks require STUDYHUB_TEST_ORIGIN and STUDYHUB_EXPECT_MODE=offline or live.",
    );
  const target = new URL(address);
  if (
    !["https:", "http:"].includes(target.protocol) ||
    target.href !== target.origin + "/"
  )
    throw Error(
      "Use only the test site's HTTP(S) origin, without credentials, path or query.",
    );
  return target.origin;
}
const port = offline ? 5173 : 5174;
const baseURL = site ? testOrigin() : "http://localhost:" + port;
export default defineConfig({
  testDir: "./tests",
  testMatch: site
    ? "**/course.offline.spec.ts"
    : offline
      ? "**/*.offline.spec.ts"
      : "**/*.mock.spec.ts",
  timeout: site
    ? 1050000
    : process.env.STUDYHUB_CAPTURE === "1"
      ? 120000
      : 60000,
  expect: { timeout: site ? 100000 : 10000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL,
    channel: process.env.PW_CHANNEL || undefined,
    viewport: { width: 1360, height: 900 },
  },
  webServer: site
    ? undefined
    : {
        command: offline
          ? "npm run dev -- --port 5173 --strictPort"
          : "npm run dev:mock",
        url: baseURL,
        reuseExistingServer: !process.env.CI,
      },
});
