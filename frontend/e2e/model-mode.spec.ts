import { expect, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }
import { frozenQuery } from "./frozen-query"

type SearchResult = components["schemas"]["SearchResponse"]

test("the storefront reports the server's configured search mode", async ({ page, request }) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires a seeded stand")
  const status = await request.get("/api/v1/model-status")
  const { mode } = await status.json()
  test.skip(mode === "live" && process.env.E2E_REVIEW_MODE !== "live", "Requires a live opt-in")
  test.setTimeout(120_000)
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
    localStorage.setItem("needle.demo-layer", "true")
  })
  const search = () => page.waitForResponse((r) => r.url().endsWith("/api/v1/search"))
  const submitted = search()
  await page.goto(`/search?${new URLSearchParams({ q: frozenQuery("variant-02") })}`)
  const response = await submitted
  expect(response.request().postDataJSON().use_model).toBe(true)
  const result: SearchResult = await response.json()
  expect(result.trace.model_mode).toBe(mode)
  const notice = result.trace.model_fallback ? ru.modelRulesResult : ru.modelSelectedResult
  await expect(page.getByText(notice)).toBeVisible()
  await page.getByRole("button", { name: ru.trace }).click()
  await expect(
    page.getByText(mode === "rules" ? ru.modeRules : mode === "live" ? ru.modeLive : ru.modeCache),
  ).toBeVisible()
  if (!result.trace.model_fallback) {
    await expect(page.getByText(ru.traceModelSelect)).toBeVisible()
    const repeated = search()
    await page.reload()
    const cached: SearchResult = await (await repeated).json()
    expect(cached.trace.model_calls).toBe(0)
    await page.getByRole("button", { name: ru.trace }).click()
    await expect(page.getByText(ru.cacheHit).first()).toBeVisible()
  }
  await page.keyboard.press("Escape")
})
