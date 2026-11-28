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
    const demo = page.getByRole("button", { name: common.shell.menu })
    await demo.focus()
    await demo.press("Enter")
    await expect(model).toBeHidden()
    await page.getByRole("switch", { name: common.demo.label }).press("Space")
    await expect(model).toBeVisible()
    await expect(page.getByRole("combobox", { name: search.profileLabel })).toBeVisible()
    await model.press("Escape")
    await expect(model).toBeHidden()
    await expect(demo).toBeFocused()
    await expect(page.getByRole("contentinfo")).toHaveCount(0)
    await expect(
      page.getByRole("banner").getByRole("combobox", { name: search.label }),
    ).toBeVisible()
    await page.getByRole("link", { name: common.shell.staff }).click()
    await expect(
      page.getByRole("main").getByRole("switch", { name: common.model.label }),
    ).toBeVisible()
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

  test("the demo layer compares both engines on the same results page", async ({ page }) => {
    const query = "autocad"
    await page.goto(`/search?q=${query}&profile=2&demo=1`)
    await expect(page.locator("[data-result-row]").first()).toBeVisible()
    const url = page.url()
    const requests = ["baseline", "smart"].map((engine) =>
      page.waitForResponse((response) => {
        if (!response.url().endsWith("/evaluation/search")) return false
        const body = response.request().postDataJSON()
        return body.engine === engine && body.query === query
      }),
    )
    const compare = page.getByRole("button", { name: search.lab.compareLink })
    await compare.click()
    for (const response of await Promise.all(requests)) {
      expect(response.ok()).toBe(true)
      expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2, use_model: false })
    }
    const split = page.getByRole("region", { name: search.split.title })
    await expect(split.getByRole("heading", { name: search.split.smart })).toBeVisible()
    await expect(split.getByRole("heading", { name: search.split.baseline })).toBeVisible()
    await expect(page).toHaveURL(url)
    await compare.click()
    await expect(page.locator("[data-result-row]").first()).toBeVisible()
  })

  test("turning the demo layer off keeps the same results without extra controls", async ({
    page,
  }) => {
    await page.goto("/search?q=autocad")
    const rows = page.locator("[data-result-row] h3")
    await expect(rows.first()).toBeVisible()
    const shopper = await rows.allTextContents()
    await expect(page.getByRole("button", { name: search.trace })).toHaveCount(0)
    await expect(page.getByRole("button", { name: search.lab.compareLink })).toHaveCount(0)
    await page.getByRole("button", { name: common.shell.menu }).click()
    await page.getByRole("switch", { name: common.demo.label }).press("Space")
    await expect(page.getByRole("button", { name: search.trace })).toBeVisible()
    await expect(rows).toHaveText(shopper)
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
