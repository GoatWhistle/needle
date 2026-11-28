import { expect, test } from "@playwright/test"
import search from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import staff from "../src/shared/i18n/locales/en/staff.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

test.describe("buyer demo shell", () => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "en")
      localStorage.setItem("needle.use-model", "false")
    })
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
    expect(response.request().postDataJSON()).not.toHaveProperty("use_model")
    await expect(page.getByRole("article").first()).toBeVisible()
    await expect(page).toHaveURL(/profile=2/)
    await page.goBack()
    await page.getByRole("link", { name: search.start.catalogue }).click()
    const categories = page.getByRole("navigation", { name: search.categoryShortcuts })
    await expect(categories.getByRole("button")).toHaveCount(6)
    const examples = page.getByRole("region", { name: search.try })
    await expect(examples.getByRole("button")).toHaveCount(5)
    for (const [category, name] of Object.entries(search.categoryLabels)) {
      const requested = page.waitForResponse((response) =>
        response.url().endsWith("/api/v1/search"),
      )
      await categories.getByRole("button", { name, exact: true }).click()
      const response = await requested
      expect(response.ok()).toBe(true)
      expect(response.request().postDataJSON()).toMatchObject({
        customer_id: 2,
        query: ru.categoryQueries[category as keyof typeof ru.categoryQueries],
      })
      const result = await response.json()
      expect(result.available_count).toBeGreaterThan(0)
      await expect(page).toHaveURL(/profile=2/)
      await page.goBack()
    }
    const typed = page.waitForResponse((response) => response.url().endsWith("/api/v1/search"))
    await examples.getByRole("button", { name: search.exampleShortcuts.layout }).click()
    expect((await typed).request().postDataJSON()).toMatchObject({ query: "rfcgthcrbq" })
  })

  test("result views switch on the same search", async ({ page }) => {
    const query = "autocad"
    let searches = 0
    page.on("request", (request) => {
      if (request.url().endsWith("/api/v1/search")) searches++
    })
    await page.goto(`/search?q=${query}&profile=2`)
    await expect(page.locator("[data-result-row]").first()).toBeVisible()
    const request = page.waitForResponse((response) => {
      if (!response.url().endsWith("/evaluation/search")) return false
      const body = response.request().postDataJSON()
      return body.engine === "baseline" && body.query === query
    })
    const views = page.getByRole("navigation", { name: search.views.label })
    await views.getByRole("link", { name: search.views.compare }).click()
    const response = await request
    expect(response.ok()).toBe(true)
    expect(response.request().postDataJSON()).toMatchObject({ customer_id: 2, use_model: false })
    const split = page.getByRole("region", { name: search.split.title })
    await expect(split.getByRole("heading", { name: search.split.smart })).toBeVisible()
    await expect(split.getByRole("heading", { name: search.split.baseline })).toBeVisible()
    await expect(page).toHaveURL(/tab=compare/)
    await views.getByRole("link", { name: search.views.trace }).click()
    await expect(page.getByRole("region", { name: search.trace })).toBeVisible()
    await views.getByRole("link", { name: search.views.products }).click()
    await expect(page.locator("[data-result-row]").first()).toBeVisible()
    expect(searches).toBe(1)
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
