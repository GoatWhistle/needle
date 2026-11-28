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
    await expect(model).toBeVisible()
    await expect(page.getByRole("combobox", { name: search.profileLabel })).toBeVisible()
    await model.press("Escape")
    await expect(model).toBeHidden()
    await expect(demo).toBeFocused()
    await expect(page.getByRole("contentinfo")).toHaveCount(0)
    await expect(
      page.getByRole("banner").getByRole("combobox", { name: search.label }),
    ).toBeVisible()
    await demo.click()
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

  test("a buyer can compare their own search and return to its results", async ({ page }) => {
    const query = "autocad"
    await page.goto(`/search?q=${query}&profile=2`)
    const requests = ["baseline", "smart"].map((engine) =>
      page.waitForResponse((response) => {
        if (!response.url().endsWith("/evaluation/search")) return false
        const body = response.request().postDataJSON()
        return body.engine === engine && body.query === query
      }),
    )
    await page.getByRole("link", { name: search.lab.compareLink }).click()
    for (const response of await Promise.all(requests)) {
      expect(response.ok()).toBe(true)
      expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2, use_model: false })
    }
    const field = page.getByRole("combobox", { name: search.label })
    const comparison = page.getByRole("region", { name: search.lab.title })
    await expect(comparison.getByRole("radio", { name: search.lab.labels.custom })).toBeChecked()
    await expect(field).toHaveValue(query)
    await comparison.getByRole("radio", { name: search.lab.labels.layout }).check()
    await expect(field).toHaveValue(search.lab.queries.layout)
    await comparison.getByRole("radio", { name: search.lab.labels.custom }).check()
    await expect(field).toHaveValue(query)
    await page.goBack()
    await expect(page).toHaveURL(/q=autocad&profile=2/)
    await expect(page.getByRole("article").first()).toBeVisible()
  })

  test("comparison uses both engines and opens the actual result for the current buyer", async ({
    page,
  }) => {
    const smart = page.waitForResponse(
      (r) =>
        r.url().endsWith("/evaluation/search") && r.request().postDataJSON().engine === "smart",
    )
    const baseline = page.waitForResponse(
      (r) =>
        r.url().endsWith("/evaluation/search") && r.request().postDataJSON().engine === "baseline",
    )
    await page.goto("/search?profile=2")
    await page
      .getByRole("navigation", { name: search.lab.title })
      .getByRole("link", { name: search.lab.queries.layout })
      .click()
    for (const response of await Promise.all([smart, baseline])) {
      expect(response.ok()).toBe(true)
      expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2, use_model: false })
    }
    const comparison = page.getByRole("region", { name: search.lab.title })
    await expect(comparison.getByText(search.empty)).toBeVisible()
    const plate = comparison.locator("figure")
    const photo = await plate.locator("img").boundingBox()
    const caption = await plate.locator("figcaption").boundingBox()
    expect(caption && caption.x + caption.width).toBeLessThanOrEqual((photo?.x ?? 0) + 1)
    await comparison.getByRole("radio", { name: search.lab.labels.server }).check()
    const result = page.waitForResponse((r) => r.url().endsWith("/api/v1/search"))
    await comparison.getByRole("button", { name: search.lab.open }).click()
    expect((await result).request().postDataJSON()).toMatchObject({ customer_id: 2 })
    await expect(page.getByRole("heading", { name: search.clarify })).toBeVisible()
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
