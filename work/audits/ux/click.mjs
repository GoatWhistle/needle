import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"
import common from "../../../frontend/src/shared/i18n/locales/ru/common.json" with { type: "json" }
import search from "../../../frontend/src/shared/i18n/locales/ru/search.json" with { type: "json" }

const out = process.env.OUT
const browser = await chromium.launch()
for (const [width, height] of [[1440, 900], [390, 844]]) {
  const page = await browser.newPage({ viewport: { width, height } })
  await page.addInitScript(() => {
    localStorage.setItem("app-theme", "dark")
    localStorage.setItem("app-locale", "ru")
    localStorage.setItem("needle.use-model", "false")
    localStorage.setItem("needle.demo-layer", "true")
  })
  const errors = []
  page.on("pageerror", (e) => errors.push(e.message))
  await page.goto("http://127.0.0.1:8081/search?q=rfcgthcrbq")
  await page.locator("[data-result-row]").first().waitFor()
  await page.getByRole("button", { name: search.lab.compareLink }).click()
  await page.getByRole("heading", { name: search.split.smart }).first().waitFor()
  await page.waitForTimeout(800)
  await page.screenshot({ path: `${out}/split-${width}.png` })
  await page.getByRole("button", { name: search.trace }).click()
  await page.waitForTimeout(600)
  await page.screenshot({ path: `${out}/trace-${width}.png` })
  await page.keyboard.press("Escape")
  await page.getByRole("button", { name: common.shell.menu }).click()
  await page.waitForTimeout(600)
  await page.screenshot({ path: `${out}/menu-${width}.png` })
  console.log(width, await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), errors)
  await page.close()
}
await browser.close()
