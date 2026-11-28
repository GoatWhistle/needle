import { expect, test } from "@playwright/test"
import common from "../src/shared/i18n/locales/en/common.json" with { type: "json" }
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }

test.describe("buyer motion", () => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "en")
    })
  })

  test("an example runs the real search and returns to a settled shelf", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "no-preference" })
    await page.goto("/search")
    const example = page.getByRole("link", { name: new RegExp(en.lab.queries.layout) })
    const field = page.getByRole("combobox", { name: en.label })
    await expect(page.getByRole("button", { name: en.voice.label })).toBeVisible()
    const position = await field.boundingBox()
    const received = page.waitForResponse((r) => r.url().endsWith("/api/v1/search"))
    await example.click()
    expect((await received).request().postDataJSON()).toMatchObject({ query: "rfcgthcrbq" })
    await expect(page.locator("[data-result-row]").first()).toBeVisible()
    await page.goBack()
    await expect(example).toBeVisible()
    await expect(page.locator("[data-search-home] [data-search-field]")).toBeVisible()
    await expect(page.locator("[data-search-home] [data-intro=true]")).toHaveCount(0)
    await expect.poll(() => field.boundingBox()).toEqual(position)
  })

  test("the keyboard clears the search in place and closes the menu", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 820 })
    await page.emulateMedia({ reducedMotion: "reduce" })
    await page.goto("/search")
    await page.getByRole("link", { name: new RegExp(en.lab.queries.layout) }).press("Enter")
    await expect(page.locator("[data-result-row]").first()).toBeVisible()
    const url = page.url()
    await page.getByRole("button", { name: en.clear }).press("Enter")
    const field = page.getByRole("combobox", { name: en.label })
    await expect(field).toBeFocused()
    await expect(field).toHaveValue("")
    await expect(page).toHaveURL(url)
    const menu = page.getByRole("button", { name: common.shell.menu })
    await menu.press("Enter")
    await expect(menu).toHaveAttribute("aria-expanded", "true")
    await menu.press("Escape")
    await expect(menu).toBeFocused()
    await expect(menu).toHaveAttribute("aria-expanded", "false")
  })
})
