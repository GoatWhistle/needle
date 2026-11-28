import { expect, test } from "@playwright/test"
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

for (const width of [390, 1440]) {
  test(`real search results fit the first screen and keep search available at ${width}px`, async ({
    page,
  }) => {
    test.skip(!process.env.E2E_BASE_URL, "Requires seeded catalogue")
    const height = 800
    await page.setViewportSize({ width, height })
    await page.emulateMedia({ reducedMotion: "reduce" })
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "ru")
      localStorage.setItem("needle.use-model", "false")
    })
    await page.goto("/search?q=microsoft%20office")
    const field = page.getByRole("combobox", { name: ru.label })
    const articles = page.locator("[data-result-row]")
    const first = articles.first()
    await expect(first).toBeVisible()
    const store = first.getByRole("link", { name: ru.store })
    const action = await store.boundingBox()
    expect(action && action.y + action.height).toBeLessThan(height * (width === 390 ? 1.2 : 1))
    const cards = await articles.evaluateAll((items) =>
      items.slice(0, 4).map((item) => {
        const { x, y } = item.getBoundingClientRect()
        return { x, y }
      }),
    )
    expect(cards).toHaveLength(4)
    expect(new Set(cards.map((card) => card.x)).size).toBe(1)
    expect(new Set(cards.map((card) => card.y)).size).toBe(4)
    const cover = await first.locator("img").boundingBox()
    const title = await first.getByRole("heading").boundingBox()
    expect(cover?.width).toBeGreaterThan(width === 390 ? 32 : 40)
    expect(cover && cover.x + cover.width).toBeLessThan(title?.x ?? 0)
    if (width === 1440) {
      const priceColumns = await articles.evaluateAll((items) =>
        items
          .slice(0, 4)
          .map((item) => item.querySelector("strong")?.getBoundingClientRect().right),
      )
      expect(new Set(priceColumns).size).toBe(1)
    }
    await page.setViewportSize({ width, height: 480 })
    await page.evaluate(() => window.scrollTo(0, 450))
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(100)
    await expect.poll(() => field.boundingBox().then((box) => box?.y)).toBeGreaterThanOrEqual(0)
    await field.focus()
    await expect(field).toBeFocused()
    await field.press("Tab")
    const clear = page.getByRole("button", { name: ru.clear })
    await expect(clear).toBeFocused()
    await clear.press("Tab")
    await expect(page.getByRole("button", { name: ru.submit, exact: true })).toBeFocused()
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  })
}

test("an unavailable named product stays ahead of four visible alternatives", async ({ page }) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires seeded catalogue")
  await page.setViewportSize({ width: 1440, height: 800 })
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
    localStorage.setItem("needle.use-model", "false")
  })
  await page.goto("/search?q=autocad")
  const cards = page.locator("[data-result-row]")
  await expect(cards.first().getByText(ru.outStock, { exact: true })).toBeVisible()
  await expect(cards.nth(4)).toBeVisible()
  const positions = await cards.evaluateAll((items) =>
    items.slice(1, 5).map((item) => item.getBoundingClientRect().y),
  )
  expect(new Set(positions).size).toBe(4)
  expect(positions).toEqual([...positions].sort((left, right) => left - right))
  expect(positions[0]).toBeLessThan(700)
})
