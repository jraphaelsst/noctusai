import type { Browser, BrowserContext, Page, TestInfo } from "@playwright/test";
import { entrar } from "./world";

/** A browser of ONE persona (own cookies/storage), same device as the running project (desktop or phone). Signed in through core's SSO chain. */
export async function comoPessoa(browser: Browser, info: TestInfo, role: string): Promise<{ page: Page; ctx: BrowserContext }> {
  const u = info.project.use;
  const ctx = await browser.newContext({
    baseURL: u.baseURL, viewport: u.viewport ?? undefined, userAgent: u.userAgent, deviceScaleFactor: u.deviceScaleFactor,
    isMobile: u.isMobile, hasTouch: u.hasTouch, locale: "pt-BR", timezoneId: "America/Sao_Paulo",
  });
  const page = await ctx.newPage();
  await entrar(page, role);
  return { page, ctx };
}
