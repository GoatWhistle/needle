import { expect, test } from "@playwright/test"
import common from "../src/shared/i18n/locales/en/common.json" with { type: "json" }
import search from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import staff from "../src/shared/i18n/locales/en/staff.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

test.describe("buyer demo shell", () => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "en")
    })
  })

  test("storefront menu exposes shopper controls", async ({ page }) => {
    await page.goto("/search?profile=2")
    const demo = page.getByRole("button", { name: common.shell.menu })
    await demo.focus()
    await demo.press("Enter")
    await expect(page.getByRole("switch", { name: common.demo.label })).toHaveCount(0)
    await page.keyboard.press("Escape")
    await expect(demo).toBeFocused()
    await expect(page.getByRole("contentinfo")).toBeVisible()
    await expect(
      page.getByRole("banner").getByRole("combobox", { name: search.label }),
    ).toBeVisible()
    await page.getByRole("link", { name: common.shell.staff }).click()
  })

  test("landing category chips and query examples submit real searches with the buyer profile", async ({
    page,
  }) => {
    await page.goto("/search?profile=2")
    const homeCategories = page.getByRole("navigation", { name: search.categoryShortcuts })
    const homeSearch = page.waitForResponse((response) => response.url().endsWith("/api/v1/search"))
    await homeCategories
      .getByRole("button", { name: search.categoryLabels.office, exact: true })
      .click()
    const response = await homeSearch
    expect(response.ok()).toBe(true)
    expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2 })
    await expect(page.getByRole("article").first()).toBeVisible()
    await expect(page).toHaveURL(/profile=2/)
    await page.goBack()
    await page.getByRole("link", { name: search.start.catalogue }).click()
    const categories = page.getByRole("navigation", { name: search.categoryShortcuts })
    await expect(categories.getByRole("button")).toHaveCount(6)
    const examples = page.getByRole("region", { name: search.try })
    await expect(examples.getByRole("button")).toHaveCount(5)
    const categoryIds = {
      os: [2050, 2052, 5184, 222320, 445047],
      antivirus: [650],
      office: [870, 872, 1145, 26650, 222323],
      backup: [1033],
      servers: [86563],
      laptops: [70824],
    }
    for (const key of Object.keys(categoryIds) as (keyof typeof categoryIds)[]) {
      const name = search.categoryLabels[key]
      const requested = page.waitForResponse((response) =>
        response.url().endsWith("/api/v1/search"),
      )
      await categories.getByRole("button", { name, exact: true }).click()
      const response = await requested
      expect(response.ok()).toBe(true)
      expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2 })
      const result = await response.json()
      expect(result.query).toBe(ru.categoryQueries[key])
      expect(categoryIds[key]).toContain(result.groups[0]?.products[0]?.category_id)
      expect(result.available_count).toBeGreaterThan(0)
      await expect(page).toHaveURL(/profile=2/)
      await page.goBack()
    }
    const typed = page.waitForResponse((response) => response.url().endsWith("/api/v1/search"))
    await examples.getByRole("button", { name: search.exampleShortcuts.layout }).click()
    expect((await typed).request().postDataJSON()).toMatchObject({ query: "rfcgthcrbq" })
  })

  test("legacy comparison links open a normal search", async ({ page }) => {
    await page.goto("/search?compare=max+patrol&demo=1")
    await expect(page.locator("[data-result-row]").first()).toBeVisible({ timeout: 90_000 })
    await expect(page.getByRole("button", { name: search.trace })).toHaveCount(0)
  })

  test("public staff view shows the synthetic sample", async ({ page }) => {
    await page.goto("/staff#staff-analyst")
    await expect(page.getByText(staff.samplePeriod)).toBeVisible()
    await expect(page.getByRole("button", { name: staff.proposals.analyze })).toHaveCount(0)
  })
})
