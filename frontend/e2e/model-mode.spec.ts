import { expect, test } from "@playwright/test"
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

test.use({ locale: "ru-RU" })

test("storefront preserves buyer results without exposing team diagnostics", async ({
  page,
  request,
}) => {
  test.skip(
    !process.env.E2E_BASE_URL || process.env.E2E_REVIEW_MODE !== "live",
    "Requires the seeded live stand",
  )
  test.setTimeout(120_000)
  const calls: string[] = []
  page.on("request", (req) => calls.push(new URL(req.url()).pathname))
  await page.goto("/search?q=max+patrol&demo=1&compare=max+patrol")
  const first = page.getByRole("article").first()
  await expect(first).toContainText(/MaxPatrol/i, { timeout: 90_000 })
  await expect(first).toContainText(ru.renewalOnly)
  expect(calls).not.toContain("/api/v1/model-status")
  for (const path of [
    "model-status",
    "evaluation/runs",
    "metrics",
    "proposals",
    "analysis/attempts",
  ]) {
    expect((await request.get("/api/v1/" + path)).status()).toBe(404)
  }
  expect((await request.get("/api/v1/families/-528223/positions")).ok()).toBe(true)
  const metrics = await request.get("/api/v1/store/metrics?synthetic=false")
  expect(metrics.ok()).toBe(true)
  expect(await metrics.json()).not.toHaveProperty("measurements")
})

test("landing page only runs a search when the shopper chooses an example", async ({ page }) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the public stand")
  const paths: string[] = []
  page.on("request", (req) => paths.push(new URL(req.url()).pathname))
  await page.goto("/search")
  const examples = page.getByRole("region", { name: ru.start.tryNeedle })
  await expect(examples.getByRole("link")).toHaveCount(4)
  expect(paths).not.toContain("/api/v1/evaluation/search")
  expect(paths).not.toContain("/api/v1/search")
  await examples.getByRole("link").first().click()
  await expect(page.locator("[data-result-row]").first()).toBeVisible({ timeout: 60_000 })
})
