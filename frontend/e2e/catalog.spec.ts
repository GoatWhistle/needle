import { expect, type Page, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"

import common from "../src/shared/i18n/locales/ru/common.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }
import staff from "../src/shared/i18n/locales/ru/staff.json" with { type: "json" }

import { frozenQuery } from "./frozen-query"

type Search = components["schemas"]["SearchResponse"]

function nextSearch(page: Page, query: string) {
  return page.waitForResponse((response) => {
    const request = response.request()
    return (
      new URL(response.url()).pathname === "/api/v1/search" &&
      request.method() === "POST" &&
      request.postDataJSON()?.query === query
    )
  })
}

async function openSearch(page: Page, query: string): Promise<Search> {
  const completed = nextSearch(page, query)
  await page.goto(`/search?${new URLSearchParams({ q: query })}`)
  const response = await completed
  expect(response.ok()).toBeTruthy()
  return response.json()
}

test.describe("live catalog", () => {
  test.skip(!process.env.E2E_BASE_URL, "Requires the seeded Compose catalog")
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => localStorage.setItem("needle.use-model", "false"))
  })

  test("switching a demo profile resubmits the query in a separate buyer session", async ({
    page,
  }) => {
    await page.addInitScript(() => localStorage.setItem("app-locale", "ru"))
    const query = frozenQuery("organizer-01")
    const anonymous = await openSearch(page, query)
    expect(anonymous.trace.segment).toBe("smb")
    await page.getByRole("button", { name: common.shell.demo }).click()
    const buyer = page.getByRole("combobox", { name: ru.profileLabel })
    await buyer.click()
    const selected = nextSearch(page, query)
    await page
      .getByRole("option", { name: new RegExp(ru.segmentGovernment) })
      .first()
      .click()
    const response = await selected
    expect(response.ok()).toBeTruthy()
    const personalized: Search = await response.json()
    expect(personalized.trace.customer_id).toBe(3)
    expect(personalized.trace.segment).toBe("government")
    expect(personalized.session_id).not.toBe(anonymous.session_id)
    await expect(page).toHaveURL(/profile=3/)
    await page.goBack()
    await expect(buyer).toContainText(ru.profileAnonymous)
  })

  test("the buyer can inspect Astra, server families and a substitute recorded by staff", async ({
    page,
  }) => {
    await page.addInitScript(() => localStorage.setItem("app-locale", "ru"))
    const main = page.getByRole("main")
    const astra = await openSearch(page, ru.exampleQuery)
    const top = astra.groups[0]?.products[0]
    expect(top?.name).toMatch(/Astra Linux Special Edition/i)
    await expect(main.getByText(top?.name ?? "", { exact: true }).first()).toBeVisible()
    const primary = main.getByRole("article").first()
    await expect(primary).toContainText(/Astra Linux Special Edition/i)
    const variant = ru.exampleQuery.split(" ").at(-1)
    expect(variant).toBeTruthy()
    await expect(primary.getByText(new RegExp(variant ?? "", "i")).first()).toBeVisible()
    await expect(main.getByRole("heading", { name: ru.complements }).first()).toBeVisible()
    const trace = main.getByRole("button", { name: ru.trace })
    await trace.click()
    await expect(page.getByRole("dialog", { name: ru.trace })).toBeVisible()
    await page.keyboard.press("Escape")
    expect(astra.available_count).toBeGreaterThanOrEqual(4)
    const server = await openSearch(page, frozenQuery("edge-05"))
    expect(server.groups.map((group) => group.label).sort()).toEqual(["hardware", "software"])
    for (const group of server.groups) {
      const available = group.products.filter((product) => product.available)
      expect(new Set(available.map((product) => product.family_id)).size).toBeGreaterThanOrEqual(4)
      await expect(main.getByText(available[0]?.name ?? "", { exact: true }).first()).toBeVisible()
    }
    const query = frozenQuery("edge-02")
    const absent = await openSearch(page, query)
    const substitute = absent.groups
      .flatMap((group) => group.products)
      .find((p) => p.verdict === "substitute")
    expect(substitute).toBeDefined()
    await expect(main.getByText(substitute?.name ?? "", { exact: true }).first()).toBeVisible()
    const header = page.getByRole("banner")
    await header.getByRole("button", { name: common.shell.demo }).click()
    await header.getByRole("link", { name: common.shell.staff }).click()
    await page.getByRole("combobox", { name: staff.filters.source }).click()
    await page.getByRole("option", { name: staff.filters.live }).click()
    await expect(
      main.locator('a[href*="/search?"]').filter({ hasText: query }).first(),
    ).toBeVisible()
    await page.getByRole("link", { name: staff.runsNav, exact: true }).click()
    await expect(main.getByRole("columnheader", { name: /BM25/ })).toBeVisible()
  })

  test("long clarification choices wrap and filter on a phone", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 })
    const result = await openSearch(page, frozenQuery("edge-06"))
    const group = result.groups.find((g) => g.products.length > 0)
    const category = group?.products[0]?.category
    if (!category) throw new Error("Expected a catalog category for clarification")
    const choice = page.getByRole("button", { name: category, exact: true })
    await choice.click()
    await expect(choice).toHaveAttribute("aria-pressed", "true")
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  })

  test("a long unbroken query fits the phone and shows the empty result", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 })
    await page.addInitScript(() => localStorage.setItem("app-locale", "ru"))
    const result = await openSearch(page, "zzqxyz".repeat(36))
    expect(result.available_count).toBe(0)
    await expect(page.getByText(ru.empty, { exact: true })).toBeVisible()
    await expect(page.locator("main [data-skeleton]")).toHaveCount(0)
    await expect(page.getByRole("heading", { name: ru.results })).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(375)
  })

  test("wrong keyboard layout offers a real product and returns Kaspersky", async ({ page }) => {
    await page.goto("/search")
    const input = page.getByRole("banner").getByRole("search").getByRole("combobox")
    const query = "rfcgthcrbq"
    await input.fill(query)
    await expect(
      page
        .getByRole("option")
        .filter({ hasText: /Kaspersky/i })
        .first(),
    ).toBeVisible()
    await input.press("Escape")
    const completed = nextSearch(page, query)
    await input.press("Enter")
    const result: Search = await (await completed).json()
    expect(result.intent.vendor).toBe("kaspersky")
    await expect(
      page.getByRole("main").getByText("Kaspersky Standard", { exact: true }).first(),
    ).toBeVisible()
  })
})
