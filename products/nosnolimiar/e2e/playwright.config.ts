import { defineConfig } from "@playwright/test";

/** One story, told in order against one world (`stack/subir.py`): one worker, no retry. A journey that fails is a finding, not a flake to repeat. */
export default defineConfig({
  testDir: "./jornadas",
  outputDir: "./.run/test-results",
  workers: 1,
  fullyParallel: false,
  retries: 0,
  timeout: 180_000,
  expect: { timeout: 10_000 },
  reporter: [["list"], ["json", { outputFile: ".run/resultado.json" }]],
  use: { locale: "pt-BR", timezoneId: "America/Sao_Paulo", trace: "retain-on-failure", screenshot: "only-on-failure", actionTimeout: 10_000, navigationTimeout: 15_000 },
});
