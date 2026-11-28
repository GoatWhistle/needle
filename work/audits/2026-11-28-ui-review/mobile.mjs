import { mkdirSync, writeFileSync } from "node:fs"
import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const base = process.env.BASE_URL ?? "http://127.0.0.1:8080"
const output = new URL(`./${process.argv[2] ?? "after"}/`, import.meta.url).pathname
const q = (term) => `/search?${new URLSearchParams({ q: term, demo: "1" })}`
const antivirus = q("антивирус для 50 компьютеров")
mkdirSync(output, { recursive: true })
const browser = await chromium.launch()
const observations = []

async function inspect(page, name) {
  const stats = await page.evaluate(() => {
    const visible = (element) =>
      element.getBoundingClientRect().width > 1 &&
      element.getBoundingClientRect().height > 1 &&
      getComputedStyle(element).visibility !== "hidden" &&
      !element.closest("[inert], [hidden], [aria-hidden=true]")
    const target = (element) => {
      const box = element.getBoundingClientRect()
      const visual = getComputedStyle(element)
      const before = getComputedStyle(element, "::before")
      const end = visual.position === "relative" && before.content !== "none" ? before : null
      return {
        label: (element.getAttribute("aria-label") ?? element.textContent ?? "").trim().slice(0, 100),
        width: Math.round(box.width),
        height: Math.round(box.height - Math.min(0, parseFloat(end?.top) || 0) -
          Math.min(0, parseFloat(end?.bottom) || 0)),
      }
    }
    return {
      rows: [...document.querySelectorAll("[data-result-row]")].filter((element) => {
        const box = element.getBoundingClientRect()
        return box.height > 0 && box.top >= 0 && box.bottom <= innerHeight
      }).length,
      overflow: document.documentElement.scrollWidth - innerWidth,
      targets: [
        ...document.querySelectorAll("button:not(:disabled), a[href], [role=option], label:has(input:not(:disabled))"),
      ].filter(visible).map(target).filter((item) => item.width < 44 || item.height < 44),
      text: [...document.querySelectorAll("body *")].filter(
        (element) => visible(element) && parseFloat(getComputedStyle(element).fontSize) < 13 &&
          [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent.trim()),
      ).map((element) => (element.textContent ?? "").trim().slice(0, 100)),
    }
  })
  observations.push({ name, ...stats })
}

const page = await browser.newPage({
  viewport: { width: 375, height: 812 },
  locale: "en-US",
  colorScheme: "dark",
  reducedMotion: "reduce",
})
await page.goto(base + "/search", { waitUntil: "networkidle" })
observations.push({ defaults: await page.locator("html").evaluate((html) => ({
  language: html.lang, theme: html.dataset.theme,
})) })
await inspect(page, "home")
await page.screenshot({ path: `${output}home-375-light.png` })
await page.getByRole("combobox").first().fill("kaspersky standard")
await page.getByRole("option").first().waitFor()
await inspect(page, "suggestions")
await page.screenshot({ path: `${output}suggestions-375-light.png` })
await page.goto(base + antivirus)
await page.locator("[data-result-row]").first().waitFor()
await inspect(page, "results")
await page.screenshot({ path: `${output}antivirus-375-light.png` })
await page.getByRole("button", { name: /BM25/ }).click()
await page.getByRole("heading", { name: "BM25", exact: true }).waitFor()
await inspect(page, "comparison")
await page.screenshot({ path: `${output}comparison-375-light.png` })
await page.goto(base + q("офис под линукс"))
await page.locator("#recovery-examples").waitFor()
await page.screenshot({ path: `${output}linux-375-light.png` })
await inspect(page, "linux")
await page.goto(base + "/staff")
await page.locator("#daily-trend").waitFor()
await inspect(page, "staff")
await page.locator("#daily-trend").scrollIntoViewIfNeeded()
await page.screenshot({ path: `${output}trend-375-light.png` })
await page.goto(base + "/staff#staff-benchmarks")
await page.locator("#evaluation-report table, #evaluation-report dl").first().waitFor()
await inspect(page, "runs")
await page.screenshot({ path: `${output}runs-375-light.png` })
await page.goto(base + "/search?demo=1")
await page.getByRole("button", { name: "Демо", exact: true }).click()
await inspect(page, "demo")
await page.screenshot({ path: `${output}demo-375-light.png` })
await page.setViewportSize({ width: 1440, height: 900 })
await page.goto(base + antivirus)
await page.locator("[data-result-row]").first().waitFor()
await inspect(page, "results-desktop")
await page.screenshot({ path: `${output}demo-results-1440-light.png` })
await page.getByRole("button", { name: /BM25/ }).click()
await page.getByRole("heading", { name: "BM25", exact: true }).waitFor()
await inspect(page, "comparison-desktop")
await page.screenshot({ path: `${output}comparison-1440-light.png` })
await browser.close()
writeFileSync(`${output}geometry.json`, JSON.stringify(observations, null, 2) + "\n")
console.log(observations.map(({ name, rows, overflow, targets, text, defaults }) => defaults ??
  { name, rows, overflow, targets: targets.length, smallText: text.length }))
