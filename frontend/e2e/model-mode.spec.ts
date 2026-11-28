import { expect, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import common from "../src/shared/i18n/locales/ru/common.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

import { frozenQuery } from "./frozen-query"

type SearchResult = components["schemas"]["SearchResponse"]

test("a buyer compares the same search on rules, with the provider and from cache", async ({
  page,
}) => {
  test.skip(
    !process.env.E2E_BASE_URL || process.env.E2E_REVIEW_MODE !== "live",
    "Requires an explicitly enabled local provider",
  )
  test.setTimeout(150_000)
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
    localStorage.setItem("needle.demo-layer", "true")
    if (localStorage.getItem("needle.use-model") === null) {
      localStorage.setItem("needle.use-model", "false")
    }
  })
  const search = () =>
    page.waitForResponse(
      (r) => r.url().endsWith("/api/v1/search") && r.request().method() === "POST",
    )
  const rules = search()
  await page.goto(`/search?${new URLSearchParams({ q: frozenQuery("variant-02") })}`)
  const initial: SearchResult = await (await rules).json()
  expect(initial.trace.model_mode).toBe("rules")
  expect(initial.trace.model_calls).toBe(0)
  await page.getByRole("button", { name: common.shell.menu }).click()
  const toggle = page.getByRole("switch", { name: common.model.label })
  await expect(toggle).not.toBeChecked()
  const live = search()
  await toggle.focus()
  await toggle.press("Space")
  const response = await live
  expect(response.request().postDataJSON().use_model).toBe(true)
  const actual: SearchResult = await response.json()
  expect(actual.trace.model_mode).toBe("live")
  await page.getByRole("button", { name: ru.trace }).click()
  await expect(page.getByText(ru.modeLive)).toBeVisible()
  const repeated = search()
  await page.reload()
  const cached: SearchResult = await (await repeated).json()
  expect(cached.trace.model_calls).toBe(0)
  await page.getByRole("button", { name: ru.trace }).click()
  await expect(page.getByText(ru.cacheHit).first()).toBeVisible()
  await page.keyboard.press("Escape")
  await page.getByRole("button", { name: common.shell.menu }).click()
  await page.getByRole("link", { name: common.shell.staff }).click()
  await expect(toggle).toBeChecked()
  await toggle.focus()
  await toggle.press("Space")
  await expect(toggle).not.toBeChecked()
})
