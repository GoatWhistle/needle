import assert from "node:assert/strict"
import { copyFile, mkdir, mkdtemp, rm } from "node:fs/promises"
import { tmpdir } from "node:os"
import path from "node:path"
import { createRequire } from "node:module"

const REPO = path.resolve(import.meta.dirname, "../..")

const { chromium } = createRequire(path.join(REPO, "frontend/package.json"))("@playwright/test")
const baseURL = process.env.E2E_BASE_URL || "http://127.0.0.1:8080"
const output = path.join(REPO, "docs", "images")
const staging = await mkdtemp(path.join(tmpdir(), "needle-screens-"))
const files = []

async function take(page, name, theme, clip) {
  await page.evaluate(async () => {
    await document.fonts.ready
    await Promise.all([...document.images].filter((img) => {
      const rect = img.getBoundingClientRect()
      return rect.width > 0 && rect.bottom > 0 && rect.top < innerHeight
    }).map((img) => img.decode()))
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
  })
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), page.viewportSize().width)
  const file = `${name}.${theme}.png`
  await page.screenshot({ path: path.join(staging, file), animations: "disabled", clip })
  files.push(file)
}

async function capture(browser, theme) {
  const context = await browser.newContext({
    baseURL, locale: "ru-RU", colorScheme: theme, reducedMotion: "reduce",
    viewport: { width: 1440, height: 820 }, deviceScaleFactor: 2,
  })
  try {
    await context.addInitScript((mode) => {
      localStorage.setItem("app-locale", "ru")
      localStorage.setItem("app-theme", mode)
      localStorage.setItem("needle.use-model", "false")
    }, theme)
    const page = await context.newPage()
    await page.goto("/search")
    await page.getByRole("region", { name: "Товары каталога" }).getByRole("article").first().waitFor()
    await take(page, "storefront", theme)
    await page.getByRole("link", { name: /Раскладка.*rfcgthcrbq/ }).click()
    const comparison = page.getByRole("region", { name: "Разбор запроса" })
    await comparison.getByText("Kaspersky Standard", { exact: true }).waitFor()
    await comparison.getByText("Товары не найдены", { exact: true }).waitFor()
    const header = page.getByRole("combobox", { name: "Что вы ищете?" })
    await header.fill("")
    await header.blur()
    await comparison.getByText("Kaspersky Standard", { exact: true }).waitFor()
    for (const [name, width, height] of [["compare", 1440, 820], ["compare-mobile", 375, 812]]) {
      await page.setViewportSize({ width, height })
      const panel = await comparison.boundingBox()
      await take(page, name, theme, {
        x: 0, y: 0, width, height: Math.ceil(panel.y + panel.height + 12),
      })
    }
    await page.setViewportSize({ width: 1440, height: 820 })

    const field = page.getByRole("combobox", { name: "Что вы ищете?" })
    await field.fill("астра линукс воронеж")
    await field.press("Enter")
    const initial = page.waitForResponse((r) => new URL(r.url()).pathname.endsWith("/positions"))
    await page.getByRole("main").getByRole("article").first().locator('button[aria-haspopup="dialog"]').click()
    const family = await (await initial).json()
    const sheet = page.getByRole("dialog", { name: /Astra Linux Special Edition/i })
    await sheet.getByRole("combobox", { name: "Характеристика" }).click()
    await page.getByRole("option", { name: "Версия", exact: true }).click()
    await sheet.getByRole("combobox", { name: "Значение" }).click()
    const narrowed = page.waitForResponse((r) => {
      const url = new URL(r.url())
      return url.pathname.endsWith("/positions") && url.searchParams.get("value") === "Воронеж"
    })
    await page.getByRole("option", { name: /^Воронеж \(/u }).click()
    const result = await (await narrowed).json()
    assert.ok(result.total > 0 && result.total < family.total)
    assert.ok(result.positions.every((sku) => sku.attributes["Версия"].includes("Воронеж")))
    const first = sheet.getByRole("listitem").first()
    await first.getByTitle(result.positions[0].name, { exact: true }).waitFor()
    await first.getByRole("button").click()
    await first.locator("dl").waitFor()
    await take(page, "licence", theme)
    await page.setViewportSize({ width: 375, height: 812 })
    await take(page, "licence-mobile", theme)
    await page.setViewportSize({ width: 1440, height: 820 })

    await sheet.getByRole("button", { name: "Закрыть варианты" }).click()
    await page.getByRole("button", { name: "Меню", exact: true }).click()
    await page.getByRole("link", { name: "Кабинет магазина" }).click()
    await page.getByRole("combobox", { name: "Источник данных" }).click()
    await page.getByRole("option", { name: "Синтетические данные" }).click()
    await page.getByText("skaner-vs", { exact: true }).first().waitFor()
    await page.getByText("Нет в каталоге: зафиксирован спрос", { exact: true }).first().waitFor()
    await take(page, "staff", theme)
    console.log(`${theme}: compared both engines, filtered ${family.total} licences to ${result.total}, verified synthetic traffic`)
  } finally {
    await context.close()
  }
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH })
try {
  for (const theme of ["light", "dark"]) await capture(browser, theme)
  await mkdir(output, { recursive: true })
  for (const file of files) await copyFile(path.join(staging, file), path.join(output, file))
} finally {
  await browser.close()
  await rm(staging, { recursive: true, force: true })
}
