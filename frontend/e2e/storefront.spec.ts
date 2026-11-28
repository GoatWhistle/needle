import { expect, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import common from "../src/shared/i18n/locales/en/common.json" with { type: "json" }
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

test("a wide storefront adds product columns and its campaigns search the buyer catalogue", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "en")
    localStorage.setItem("needle.use-model", "false")
  })
  let logged = 0
  page.on("request", (request) => {
    if (request.url().endsWith("/api/v1/search")) logged++
  })
  await page.goto("/search?profile=2")
  const shelf = page.getByRole("region", { name: en.start.selection })
  await expect(shelf.getByRole("article").first()).toBeVisible()
  const columns: number[] = []
  for (const width of [375, 1440, 2560]) {
    await page.setViewportSize({ width, height: 900 })
    const bounds = await shelf.boundingBox()
    expect(bounds?.width).toBeGreaterThan(width - 100)
    const workspace = await page.locator("[data-search-home]").boundingBox()
    expect(bounds?.width).toBe(workspace?.width)
    expect(bounds?.x).toBe(workspace?.x)
    if (width === 375) {
      const examples = await page.getByRole("region", { name: en.start.tryNeedle }).boundingBox()
      expect(examples?.width).toBe(workspace?.width)
      const banner = await page.locator("[data-campaign]").first().boundingBox()
      expect(banner?.width).toBe(workspace?.width)
      expect(banner?.x).toBe(width - (banner?.x ?? 0) - (banner?.width ?? 0))
    }
    columns.push(
      await shelf
        .getByRole("list")
        .evaluate((element) => getComputedStyle(element).gridTemplateColumns.split(" ").length),
    )
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
  }
  expect(columns[0]).toBe(2)
  expect(columns[1]).toBeGreaterThan(columns[0] ?? 0)
  expect(columns[2]).toBeGreaterThan(columns[1] ?? 0)
  expect(logged).toBe(0)
  for (const key of ["office", "astra"] as const) {
    const received = page.waitForResponse((r) => r.url().endsWith("/api/v1/search"))
    await page.getByRole("button", { name: en.campaign[key].action }).click()
    const response = await received
    expect(response.ok()).toBe(true)
    expect(response.request().postDataJSON()).toMatchObject({
      customer_id: 2,
      query: ru.campaign[key].query,
    })
    await expect(page.getByRole("article").first()).toBeVisible()
    await page.goBack()
  }
})

test("the storefront browses catalog prices and preserves the buyer profile for search", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded catalogue")
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "en")
    localStorage.setItem("needle.use-model", "false")
  })
  const first = page.waitForResponse((r) => new URL(r.url()).pathname === "/api/v1/catalog")
  await page.goto("/search?profile=2")
  await page.getByRole("link", { name: en.start.catalogue }).click()
  const catalog: components["schemas"]["BrowsePageSchema"] = await (await first).json()
  const cards = page.locator("main article")
  await expect(cards).toHaveCount(catalog.items.length)
  const sample = catalog.items[0]
  if (!sample) throw Error("The seeded catalogue must contain an offer")
  await expect(cards.first().getByRole("link")).toHaveAttribute("href", sample.url)
  await expect(cards.first().getByRole("heading")).toHaveText(sample.name)
  await expect(cards.first().locator("img")).toHaveJSProperty("complete", true)
  await expect
    .poll(() =>
      cards
        .first()
        .locator("img")
        .evaluate((el) => (el instanceof HTMLImageElement ? el.naturalWidth : 0)),
    )
    .toBeGreaterThan(0)
  await page.getByRole("button", { name: en.loadMore }).click()
  await expect(cards).toHaveCount(catalog.items.length * 2)
  await page.getByRole("combobox", { name: en.catalogOrder }).click()
  const sorted = page.waitForResponse(
    (r) => new URL(r.url()).searchParams.get("order") === "price_asc",
  )
  await page.getByRole("option", { name: en.sortLow }).click()
  const cheaper: components["schemas"]["BrowsePageSchema"] = await (await sorted).json()
  await expect(cards).toHaveCount(cheaper.items.length)
  await expect(cards.first().getByRole("heading")).toHaveText(cheaper.items[0]?.name ?? "")
  const prices = cheaper.items.map((item) => item.price_kopecks)
  expect(prices).toEqual([...prices].sort((a, b) => a - b))
  await page.getByRole("combobox", { name: en.label }).fill(sample.name)
  await page.getByRole("button", { name: en.submit, exact: true }).click()
  await expect(page).toHaveURL(/profile=2.+q=/)
  await expect(page.locator("#search-query")).toHaveText(sample.name)
})

test("changing the demo profile replaces the shelf and background on the same page", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires demo profiles and offers")
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "en")
    localStorage.setItem("needle.demo-layer", "true")
  })
  await page.goto("/search")
  await page.getByRole("link", { name: en.start.catalogue }).click()
  const cards = page.locator("main article h3")
  await expect(cards).toHaveCount(16)
  const original = await cards.allTextContents()
  await page.getByRole("button", { name: common.shell.menu }).click()
  const profile = page.getByRole("combobox", { name: en.profileLabel })
  const pick = async (index: number) => {
    await profile.click()
    const received = page.waitForResponse(
      (r) =>
        new URL(r.url()).pathname === "/api/v1/catalog" &&
        new URL(r.url()).searchParams.get("customer_id") === String(index),
    )
    await page.getByRole("option").nth(index).click()
    const data: components["schemas"]["BrowsePageSchema"] = await (await received).json()
    await expect(cards).toHaveText(data.items.map((c) => c.name))
    await expect(page.locator("main [data-featured]")).toContainText(data.featured[0]?.name ?? "")
    return data.items.map((c) => c.name)
  }
  const first = await pick(1)
  const second = await pick(2)
  expect(first).not.toEqual(original)
  expect(second).not.toEqual(first)
  await page.goBack()
  await expect(cards).toHaveText(first)
})
