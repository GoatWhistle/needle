import { expect, test } from "@playwright/test"
import common from "../src/shared/i18n/locales/en/common.json" with { type: "json" }
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }

test.describe("buyer motion", () => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "en")
      localStorage.setItem("needle.use-model", "false")
      document.addEventListener("animationstart", (event) => {
        if (event.animationName === "kf-letter-in") {
          document.documentElement.dataset.corrected = "true"
        }
      })
    })
  })

  test("a pointer can replay the actual correction and return to a settled shelf", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "no-preference" })
    await page.goto("/search")
    const example = page.getByRole("link", { name: new RegExp(en.lab.queries.layout) })
    const field = page.getByRole("combobox", { name: en.label })
    const position = await field.boundingBox()
    await example.click()
    const replay = page.getByRole("button", { name: en.lab.replay })
    await expect(replay).toBeVisible()
    await expect(page.locator("html")).toHaveAttribute("data-corrected", "true")
    const count = await page.locator("figure [data-original]").count()
    expect(count).toBe(en.lab.queries.layout.length)
    await page.locator("html").evaluate((root) => root.removeAttribute("data-corrected"))
    await replay.click()
    await expect(page.locator("html")).toHaveAttribute("data-corrected", "true")
    await page.goBack()
    await expect(example).toBeVisible()
    await expect(page.locator("[data-campaign]").first()).toBeVisible()
    await expect(page.locator("[data-search-home] [data-intro=true]")).toHaveCount(0)
    await expect.poll(() => field.boundingBox()).toEqual(position)
  })

  test("reduced motion and keyboard retain the corrected word and clear the search in place", async ({
    page,
  }) => {
    await page.setViewportSize({ width: 375, height: 820 })
    await page.emulateMedia({ reducedMotion: "reduce" })
    await page.goto("/search")
    await page.getByRole("link", { name: new RegExp(en.lab.queries.layout) }).press("Enter")
    await expect(page.locator("figure [data-original]").first()).toBeVisible()
    await expect(page.getByRole("button", { name: en.lab.replay })).toHaveCount(0)
    await expect(page.locator("html")).not.toHaveAttribute("data-corrected", "true")
    const url = page.url()
    await page.getByRole("button", { name: en.clear }).press("Enter")
    const field = page.getByRole("combobox", { name: en.label })
    await expect(field).toBeFocused()
    await expect(field).toHaveValue("")
    await expect(page).toHaveURL(url)
    const menu = page.getByRole("button", { name: common.shell.demo })
    await menu.press("Enter")
    await expect(menu).toHaveAttribute("aria-expanded", "true")
    await menu.press("Escape")
    await expect(menu).toBeFocused()
    await expect(menu).toHaveAttribute("aria-expanded", "false")
  })
})
