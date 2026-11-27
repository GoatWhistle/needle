import { expect, type Page, test } from "@playwright/test"
import type { familyPositions } from "../src/entities/catalog"
import type { components } from "../src/shared/api/schema.gen"
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

type Positions = Awaited<ReturnType<typeof familyPositions>>

function nextPage(page: Page, familyId: number, offset: number, value = "") {
  return page.waitForResponse((response) => {
    const url = new URL(response.url())
    return (
      url.pathname === `/api/v1/families/${familyId}/positions` &&
      url.searchParams.get("offset") === String(offset) &&
      (url.searchParams.get("value") ?? "") === value
    )
  })
}

test("Astra variants load on expansion, paginate and filter by a real attribute value", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires seeded catalog API")
  await page.setViewportSize({ width: 375, height: 812 })
  const variantRequests: string[] = []
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.endsWith("/positions")) variantRequests.push(request.url())
  })
  await page.addInitScript(() => localStorage.setItem("app-locale", "ru"))
  const searched = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/search" &&
      response.request().method() === "POST",
  )
  await page.goto(`/search?${new URLSearchParams({ q: ru.exampleQuery })}`)
  const search: components["schemas"]["SearchResponse"] = await (await searched).json()
  const family = search.groups[0]?.products[0]
  if (!family) throw new Error("Missing Astra family")
  const article = page.getByRole("main").getByRole("article").first()
  const trigger = article.locator('button[aria-haspopup="dialog"]')
  await expect(trigger).toBeVisible()
  expect(variantRequests).toHaveLength(0)
  const first = nextPage(page, family.family_id, 0)
  await trigger.click()
  const sheet = page.getByRole("dialog", { name: family.name })
  const response = await first
  expect(response.ok()).toBeTruthy()
  const initial: Positions = await response.json()
  expect(initial.total).toBeGreaterThan(20)
  await expect(sheet.getByRole("listitem")).toHaveCount(20)
  const second = nextPage(page, family.family_id, 20)
  await sheet.getByRole("button", { name: ru.moreVariants }).click()
  const next: Positions = await (await second).json()
  expect(next.positions.some((p) => initial.positions.some((prior) => prior.id === p.id))).toBe(
    false,
  )
  await expect(sheet.getByRole("listitem")).toHaveCount(40)
  const known = [...initial.positions, ...next.positions]
  const discriminates = (attribute: string, value: string) =>
    known.some((p) => !p.attributes[attribute]?.includes(value))
  const facet = initial.facets.find(
    (f) => f.values.length > 1 && f.values.some((v) => discriminates(f.name, v)),
  )
  const value = facet?.values.find((v) => discriminates(facet.name, v))
  if (!facet || !value) throw new Error("No selectable Astra facet")
  await sheet.getByRole("combobox", { name: ru.variantAttribute }).click()
  await page.getByRole("option", { name: facet.name, exact: true }).click()
  await sheet.getByRole("combobox", { name: ru.variantValue }).click()
  const filtered = nextPage(page, family.family_id, 0, value)
  const count = facet.counts[value]
  if (count === undefined) throw new Error("Facet count missing")
  const option = ru.facetCount
    .replace("{{value}}", value)
    .replace("{{count, number}}", new Intl.NumberFormat("ru-RU").format(count))
  await page.getByRole("option", { name: option, exact: true }).click()
  const result = await filtered
  expect(new URL(result.url()).searchParams.get("attribute")).toBe(facet.name)
  const narrowed: Positions = await result.json()
  expect(narrowed.total).toBeGreaterThan(0)
  expect(narrowed.total).toBeLessThan(initial.total)
  expect(narrowed.positions.every((p) => p.attributes[facet.name]?.includes(value))).toBeTruthy()
  await expect(sheet.getByRole("listitem")).toHaveCount(narrowed.positions.length)
  await expect(
    sheet
      .getByRole("listitem")
      .first()
      .getByTitle(narrowed.positions[0]?.name ?? ""),
  ).toBeVisible()
  await sheet.getByRole("listitem").first().getByRole("button").click()
  await expect(sheet.getByRole("listitem").first().locator("dl")).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  await sheet.getByRole("button", { name: ru.closeVariants }).click()
  await expect(sheet).toBeHidden()
  await expect(trigger).toBeFocused()
})
