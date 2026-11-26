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
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
    localStorage.setItem("needle.use-model", "false")
  })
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
  const label = [ru.variants_one, ru.variants_few, ru.variants_many, ru.variants_other]
    .map((message) => message.replace("{{count, number}}", "[\\d\\s]+"))
    .join("|")
  const trigger = article.getByRole("button", { name: new RegExp(`^(?:${label})$`) })
  await expect(trigger).toBeVisible()
  const panelId = await trigger.getAttribute("aria-controls")
  if (!panelId) throw Error("The variants trigger must identify its panel")
  const variants = article.locator(`[id="${panelId}"]`)
  expect(variantRequests).toHaveLength(0)
  const first = nextPage(page, family.family_id, 0)
  await trigger.click()
  const response = await first
  expect(response.ok()).toBeTruthy()
  const initial: Positions = await response.json()
  expect(initial.total).toBeGreaterThan(20)
  await expect(variants.getByRole("listitem")).toHaveCount(20)
  const second = nextPage(page, family.family_id, 20)
  await article.getByRole("button", { name: ru.nextVariants }).click()
  const next: Positions = await (await second).json()
  expect(next.positions.some((p) => initial.positions.some((prior) => prior.id === p.id))).toBe(
    false,
  )
  const known = [...initial.positions, ...next.positions]
  const discriminates = (attribute: string, value: string) =>
    known.some((p) => !p.attributes[attribute]?.includes(value))
  const facet = initial.facets.find(
    (f) => f.values.length > 1 && f.values.some((v) => discriminates(f.name, v)),
  )
  const value = facet?.values.find((v) => discriminates(facet.name, v))
  if (!facet || !value) throw new Error("No selectable Astra facet")
  await article.getByRole("combobox", { name: ru.variantAttribute }).click()
  await page.getByRole("option", { name: facet.name, exact: true }).click()
  await article.getByRole("combobox", { name: ru.variantValue }).click()
  const filtered = nextPage(page, family.family_id, 0, value)
  await page.getByRole("option", { name: value, exact: true }).click()
  const result = await filtered
  expect(new URL(result.url()).searchParams.get("attribute")).toBe(facet.name)
  const narrowed: Positions = await result.json()
  expect(narrowed.total).toBeGreaterThan(0)
  expect(narrowed.total).toBeLessThan(initial.total)
  expect(narrowed.positions.every((p) => p.attributes[facet.name]?.includes(value))).toBeTruthy()
  await expect(variants.getByRole("listitem")).toHaveCount(narrowed.positions.length)
  await expect(variants.getByRole("listitem").first()).toContainText(
    narrowed.positions[0]?.name ?? "",
  )
  await article.getByRole("combobox", { name: ru.variantAttribute }).scrollIntoViewIfNeeded()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  await trigger.click()
  await expect(trigger).toHaveAttribute("aria-expanded", "false")
})
