import { mkdir } from "node:fs/promises"
import { join } from "node:path"
import { expect, test } from "@playwright/test"
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

for (const width of [375, 1440]) {
  for (const locale of ["ru", "en"] as const) {
    for (const theme of ["light", "dark"]) {
      test(`named offer and synthetic overview at ${width}px ${locale} ${theme}`, async ({
        page,
      }) => {
        test.skip(
          !process.env.E2E_BASE_URL || process.env.E2E_REVIEW_MODE !== "live",
          "Requires the live catalog stand",
        )
        test.setTimeout(120_000)
        await page.setViewportSize({ width, height: 900 })
        await page.addInitScript(
          ([language, color]) => {
            localStorage.setItem("app-locale", language ?? "ru")
            localStorage.setItem("app-theme", color ?? "light")
          },
          [locale, theme],
        )
        await page.goto("/search?q=max+patrol")
        const first = page.locator("[data-result-row]").first()
        await expect(first).toContainText((locale === "ru" ? ru : en).renewalOnly, {
          timeout: 90_000,
        })
        await expect(first).toContainText(/MaxPatrol/i)
        const dir = process.env.E2E_SHOPPER_SHOTS
        for (const surface of ["search", "staff"]) {
          if (surface === "staff") {
            const report = page.waitForResponse((r) => r.url().includes("/store/metrics"))
            await page.goto("/staff")
            expect((await report).ok()).toBe(true)
            await expect(page.getByRole("table").first()).toBeVisible()
          }
          expect(
            await page.evaluate(() => document.documentElement.scrollWidth),
          ).toBeLessThanOrEqual(width)
          if (dir) {
            await mkdir(dir, { recursive: true })
            await page.screenshot({ path: join(dir, `${surface}-${width}-${locale}-${theme}.png`) })
          }
        }
      })
    }
  }
}
