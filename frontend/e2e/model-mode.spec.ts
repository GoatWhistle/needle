import { expect, test } from "@playwright/test"
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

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
  const metrics = await request.get("/api/v1/store/metrics?synthetic=false")
  expect(metrics.ok()).toBe(true)
  expect(await metrics.json()).not.toHaveProperty("measurements")
})
