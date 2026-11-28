import { expect, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import ru from "../src/shared/i18n/locales/ru/staff.json" with { type: "json" }

test("the overview sends only the selected failure cluster with the current scope", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires a running analytics backend")
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
  })
  const metrics = page.waitForResponse(
    (r) =>
      new URL(r.url()).pathname.endsWith("/metrics") &&
      new URL(r.url()).searchParams.get("engine") === "smart" &&
      new URL(r.url()).searchParams.get("synthetic") === "true",
  )
  await page.goto("/staff")
  await page.getByRole("combobox", { name: ru.filters.source }).click()
  await page.getByRole("option", { name: ru.filters.synthetic }).click()
  const data: components["schemas"]["MetricsResponse"] = await (await metrics).json()
  const cluster = data.measurements.clusters[0]
  if (!cluster) throw new Error("A failure cluster is required")
  await page.route("**/api/v1/analysis", (route) =>
    route.fulfill({ json: { clusters: 1, checked: 1, created: 0, steps: [] } }),
  )
  const request = page.waitForRequest((r) => new URL(r.url()).pathname.endsWith("/analysis"))
  const row = page
    .getByRole("row")
    .filter({ has: page.getByRole("button", { name: cluster.query, exact: true }) })
  await row.locator("label").click()
  await expect(row.getByRole("checkbox")).toBeChecked()
  await page.getByRole("button", { name: ru.failures.review }).click()
  const payload = (await request).postDataJSON()
  expect(payload).toMatchObject({
    cluster_key: cluster.key,
    synthetic: true,
    days: 7,
  })
  expect(payload).not.toHaveProperty("use_model")
  await page.getByRole("link", { name: ru.quality.openAnalyst }).click()
  await expect(page).toHaveURL(/#staff-analyst$/)
})
