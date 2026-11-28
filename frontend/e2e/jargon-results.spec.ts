import AxeBuilder from "@axe-core/playwright"
import { expect, type Page, test } from "@playwright/test"
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

const wcag = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
const languages = { ru, en }

async function audit(page: Page, width: number): Promise<void> {
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  const { violations } = await new AxeBuilder({ page }).include("#main").withTags(wcag).analyze()
  expect(violations.map(({ id, nodes }) => [id, nodes.map(({ target }) => target)])).toEqual([])
}

for (const width of [375, 1440]) {
  for (const theme of ["light", "dark"] as const) {
    for (const locale of ["ru", "en"] as const) {
      test(`jargon results at ${width}px in ${theme} ${locale}`, async ({ page }, testInfo) => {
        test.skip(!process.env.E2E_BASE_URL, "Requires seeded catalogue")
        const copy = languages[locale]
        await page.setViewportSize({ width, height: 900 })
        await page.emulateMedia({ reducedMotion: "reduce" })
        await page.addInitScript(
          ({ language, chosenTheme }) => {
            localStorage.setItem("app-locale", language)
            localStorage.setItem("app-theme", chosenTheme)
            localStorage.setItem("needle.use-model", "false")
          },
          { language: locale, chosenTheme: theme },
        )
        await page.goto(`/search?q=${encodeURIComponent("1с")}`)
        await expect(page.locator("html")).toHaveAttribute("lang", locale)
        await expect(page.locator("html")).toHaveAttribute("data-theme", theme)
        await expect(
          page.getByText(copy.namedScopeAbsent.replace("{{name}}", "1С:Бухгалтерия")),
        ).toBeVisible()
        await expect(page.getByRole("heading", { name: copy.scopeNames.accounting })).toBeVisible()
        const first = page.locator("[data-result-row]").first()
        await expect(first.getByText(copy.outStock, { exact: true })).toBeVisible()
        await audit(page, width)
        await page.screenshot({ path: testInfo.outputPath("accounting.png") })

        await page.goto(`/search?q=${encodeURIComponent("мдаемон")}`)
        await expect(page.getByRole("heading", { name: copy.scopeNames.mail })).toBeVisible()
        const rows = page.locator("[data-result-row]")
        await expect(rows.nth(3)).toBeVisible()
        await expect(rows.getByText(copy.reason.exact, { exact: true })).toHaveCount(2)
        await expect(rows.getByText(copy.reason.replacement, { exact: true })).toHaveCount(2)
        await audit(page, width)
        await page.screenshot({ path: testInfo.outputPath("mail.png") })
      })
    }
  }
}
