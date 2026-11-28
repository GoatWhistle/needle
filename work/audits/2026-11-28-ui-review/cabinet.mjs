import { mkdirSync } from "node:fs"
import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const base = process.env.BASE_URL ?? "http://127.0.0.1:8080"
const folder = new URL(`./${process.argv[2]}/`, import.meta.url).pathname
mkdirSync(folder, { recursive: true })
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 375, height: 812 }, reducedMotion: "reduce" })
await page.addInitScript(() => {
  localStorage.setItem("app-locale", "ru")
  localStorage.setItem("app-theme", "light")
  localStorage.setItem("needle.use-model", "false")
})
for (const [name, selector] of [
  ["synthetic", "#synthetic-comparison"],
  ["failures", "#cluster-heading"],
]) {
  await page.goto(`${base}/staff`, { waitUntil: "networkidle" })
  await page.locator(selector).waitFor()
  await page.locator(selector).evaluate((heading) => heading.scrollIntoView({ block: "start" }))
  await page.screenshot({ path: `${folder}${name}-375-light.png` })
}
if (process.argv[2] === "after") {
  await page.goto(`${base}/staff`)
  const longQuery = page.locator("table[aria-labelledby=cluster-heading] bdi").filter({ hasText: "xspider" }).first()
  await longQuery.waitFor()
  await longQuery.scrollIntoViewIfNeeded()
  await page.screenshot({ path: `${folder}xspider-375-light.png` })
}
await page.goto(`${base}/search?demo=1&${new URLSearchParams({ q: "антивирус для 50 компьютеров" })}`)
await page.getByRole("button", { name: /BM25/ }).click()
await page.getByText("Needle", { exact: true }).last().waitFor()
await page.screenshot({ path: `${folder}bm25-375-light.png`, fullPage: true })
await browser.close()
