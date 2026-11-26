import { expect, test } from "@playwright/test"
import common from "../src/shared/i18n/locales/en/common.json" with { type: "json" }
import search from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import staff from "../src/shared/i18n/locales/en/staff.json" with { type: "json" }

test.describe("buyer demo shell", () => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "en")
      localStorage.setItem("needle.use-model", "false")
    })
  })

  test("demo keeps optional controls out of the storefront until opened", async ({ page }) => {
    await page.goto("/search?profile=2")
    const model = page.getByRole("switch", { name: common.model.label })
    await expect(model).toBeHidden()
    const demo = page.getByRole("button", { name: common.shell.demo })
    await demo.focus()
    await demo.press("Enter")
    await expect(model).toBeVisible()
    await expect(page.getByRole("combobox", { name: search.profileLabel })).toBeVisible()
    await model.press("Escape")
    await expect(model).toBeHidden()
    await expect(demo).toBeFocused()
    await expect(page.locator('footer a[href="/design-system"]')).toHaveCount(0)
    await page.goto("/staff")
    await expect(
      page.getByRole("main").getByRole("switch", { name: common.model.label }),
    ).toBeVisible()
  })

  test("landing category chips and query examples submit real searches with the buyer profile", async ({
    page,
  }) => {
    await page.goto("/search?profile=2")
    const categories = page.getByRole("navigation", { name: search.categoryShortcuts })
    await expect(categories.getByRole("button")).toHaveCount(6)
    const examples = page.getByRole("region", { name: search.try })
    await expect(examples.getByRole("button")).toHaveCount(5)
    for (const name of Object.values(search.categoryLabels)) {
      const requested = page.waitForResponse((response) =>
        response.url().endsWith("/api/v1/search"),
      )
      await categories.getByRole("button", { name, exact: true }).click()
      const response = await requested
      expect(response.ok()).toBe(true)
      expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2 })
      const result = await response.json()
      expect(result.first_category).not.toBeNull()
      expect(result.available_count).toBeGreaterThan(0)
      await expect(page).toHaveURL(/profile=2/)
      await page.goBack()
    }
    const typed = page.waitForResponse((response) => response.url().endsWith("/api/v1/search"))
    await examples.getByRole("button", { name: search.exampleShortcuts.layout }).click()
    expect((await typed).request().postDataJSON()).toMatchObject({ query: "rfcgthcrbq" })
  })
})

test("hash navigation focuses the staff heading without a pointer focus ring", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("app-locale", "en"))
  await page.goto("/staff")
  await page
    .getByRole("navigation", { name: staff.sections })
    .getByRole("link", { name: staff.analyst })
    .click()
  await expect(page).toHaveURL(/#staff-analyst$/)
  const heading = page.getByRole("main").getByRole("heading", { level: 1 })
  await expect(heading).toBeFocused()
  await expect.poll(() => heading.evaluate((el) => el.matches(":focus-visible"))).toBe(false)
})
