import { expect, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import common from "../src/shared/i18n/locales/en/common.json" with { type: "json" }
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }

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
  await page.getByRole("button", { name: en.submit }).click()
  await expect(page).toHaveURL(/profile=2.+q=/)
  await expect(page.locator("#search-query")).toHaveText(sample.name)
})

test("changing the demo profile replaces the shelf and background on the same page", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires demo profiles and offers")
  await page.addInitScript(() => localStorage.setItem("app-locale", "en"))
  await page.goto("/search")
  const cards = page.locator("main article h3")
  await expect(cards).toHaveCount(16)
  const original = await cards.allTextContents()
  await page.getByRole("button", { name: common.shell.demo }).click()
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
    await expect(page.locator('main section [aria-hidden="true"]').first()).toContainText(
      data.featured[0]?.name ?? "",
    )
    return data.items.map((c) => c.name)
  }
  const first = await pick(1)
  const second = await pick(2)
  expect(first).not.toEqual(original)
  expect(second).not.toEqual(first)
  await page.goBack()
  await expect(cards).toHaveText(first)
})
