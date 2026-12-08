import { defineConfig, devices } from "@playwright/test";

// Journeys run against the REAL stack booted by tests/campo_de_provas/run.sh (assistant serves the built SPA on :8021).
// One worker, in file order: the journeys share one database and some of them depend on what an earlier step recorded.
export default defineConfig({
  testDir: "./journeys",
  timeout: 90_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: 0, // a retry-to-green would hide exactly what this ground exists to show
  reporter: [["list"], ["html", { open: "never", outputFolder: "playwright-report" }], ["json", { outputFile: "results.json" }]],
  outputDir: "test-results",
  use: {
    baseURL: process.env.CAMPO_BASE_URL ?? "http://127.0.0.1:8021",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    locale: "pt-BR",
    timezoneId: "America/Sao_Paulo",
  },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "celular", use: { ...devices["Pixel 7"] } },
  ],
});
