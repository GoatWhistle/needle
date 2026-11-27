import { expect, test } from "@playwright/test"
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

const name = "Professional Enterprise Security Suite with Premium Support"
const vendor = "Astra Group"
const prices = [123456789012, 123456789022, 123456789032, 123456789042, 123456789052]

for (const width of [375, 1440]) {
  for (const [locale, copy] of [
    ["en", en],
    ["ru", ru],
  ] as const) {
    for (const theme of ["light", "dark"] as const) {
      test(`suggestions overlay the storefront at ${width}px in ${locale} ${theme}`, async ({
        page,
      }) => {
        await page.setViewportSize({ width, height: 800 })
        await page.emulateMedia({ colorScheme: theme, reducedMotion: "reduce" })
        await page.addInitScript((value) => localStorage.setItem("app-locale", value), locale)
        await page.route("**/api/v1/profiles", (route) => route.fulfill({ json: [] }))
        await page.route("**/api/v1/catalog?**", (route) =>
          route.fulfill({ json: { total: 0, featured: [], items: [], personalized: false } }),
        )
        await page.route("**/api/v1/suggest?**", (route) =>
          route.fulfill({
            json: prices.map((price, index) => ({
              family_id: index + 1,
              name: `${name} ${index + 1}`,
              vendor,
              price_kopecks: price,
            })),
          }),
        )
        await page.goto("/search?view=catalog")
        const field = page.getByRole("combobox", { name: copy.label })
        const shelf = page.getByRole("region", { name: copy.catalogHeading })
        await expect(shelf.getByText(copy.catalogEmpty)).toBeVisible()
        await page.evaluate(() => document.fonts.ready)
        const fieldBefore = await field.boundingBox()
        const shelfBefore = await shelf.boundingBox()
        await field.fill("ast")
        const list = page.getByRole("listbox", { name: copy.suggestions })
        const first = list.getByRole("option").first()
        await expect(list.getByRole("option")).toHaveCount(prices.length)
        expect(await field.boundingBox()).toEqual(fieldBefore)
        expect(await shelf.boundingBox()).toEqual(shelfBefore)
        const title = first.getByText(`${name} 1`, { exact: true })
        const publisher = first.getByText(vendor, { exact: true })
        await expect(publisher).toBeVisible()
        expect((await publisher.boundingBox())?.y).toBeGreaterThan(
          (await title.boundingBox())?.y ?? 0,
        )
        const price = first.locator("strong")
        await expect(price).toHaveCSS("white-space", "nowrap")
        await expect(price).toHaveCSS("font-variant-numeric", "tabular-nums")
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
        if (!shelfBefore) throw Error("The catalog shelf must be visible")
        const overlap = await list.evaluate((element, shelfY) => {
          const bounds = element.getBoundingClientRect()
          const y = Math.max(bounds.top, shelfY) + 5
          return element.contains(document.elementFromPoint(bounds.left + bounds.width / 2, y))
        }, shelfBefore.y)
        expect(overlap).toBe(true)
        await field.press("Escape")
        await expect(list).toBeHidden()
        await expect(field).toBeFocused()
      })
    }
  }
}
