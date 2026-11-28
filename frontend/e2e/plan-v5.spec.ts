import { expect, test } from "@playwright/test"
import search from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }
import staff from "../src/shared/i18n/locales/ru/staff.json" with { type: "json" }
import { frozenQuery } from "./frozen-query"

test.beforeEach(async ({ page }) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded Compose stand")
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
    localStorage.setItem("app-theme", "light")
    localStorage.setItem("needle.use-model", "false")
  })
  await page.setViewportSize({ width: 375, height: 812 })
})

test("failure rows have room for the query at 375px", async ({ page }) => {
  const term = frozenQuery("variant-48")
  await page.route("**/api/v1/analysis/attempts?**", (route) =>
    route.fulfill({ json: [{ query: term }] }),
  )
  await page.goto("/staff")
  await page.getByRole("combobox", { name: staff.filters.source }).click()
  await page.getByRole("option", { name: staff.filters.synthetic }).click()
  const row = page.locator("table[aria-labelledby=cluster-heading] tr").filter({ hasText: term })
  await expect(row).toContainText(staff.failures.status.checked)
  const query = row.getByText(term, { exact: true }).first()
  await expect(query).toBeVisible()
  expect((await query.boundingBox())?.height).toBeLessThan(65)
  const width = await row.evaluate((element) => {
    const full = element.getBoundingClientRect().width
    const term = element.querySelector("th")?.getBoundingClientRect().width ?? 0
    return Math.abs(full - term)
  })
  expect(width).toBeLessThan(1)
})

test("both synthetic comparison values fit at 375px", async ({ page }) => {
  await page.goto("/staff")
  await page.getByRole("combobox", { name: staff.filters.source }).click()
  await page.getByRole("option", { name: staff.filters.synthetic }).click()
  const report = page.locator("#synthetic-comparison").locator("xpath=../..")
  const pair = report
    .locator("strong")
    .filter({
      has: page.getByText(/^26,4\s*%$/, { exact: true }),
    })
    .filter({ has: page.getByText(/^50,0\s*%$/, { exact: true }) })
  await expect(pair).toBeVisible()
  await pair.scrollIntoViewIfNeeded()
  await expect(pair).toBeInViewport({ ratio: 1 })
})

test("staff hash navigation keeps the header and removes the programmatic focus ring", async ({
  page,
}) => {
  await page.goto("/staff#staff-analyst")
  const heading = page.getByRole("heading", { name: staff.proposals.title, level: 1 })
  await expect(heading).toBeFocused()
  await expect.soft(page.getByRole("banner")).toBeInViewport({ ratio: 1 })
  await expect(heading).toHaveCSS("outline-style", "none")
})

test("the suggestion quotes the storefront minimum for a family with variants", async ({
  page,
}) => {
  await page.goto("/search")
  await page.getByRole("combobox", { name: search.label }).fill("kaspersky standard")
  const option = page.getByRole("option").filter({ hasText: "Kaspersky Standard" }).first()
  await expect(option.locator("strong")).toHaveText(
    new RegExp(`^${search.fromPrice.split(" ")[0]}\\s+1\\s*129`),
  )
})
