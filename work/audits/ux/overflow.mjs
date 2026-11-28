import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 390, height: 844 } })
await page.goto(`http://127.0.0.1:8081${process.argv[2] ?? "/search"}`, { waitUntil: "networkidle" })
await page.waitForTimeout(800)
console.log(await page.evaluate(() => [document.documentElement.scrollWidth, ...[...document.querySelectorAll("body *")]
  .filter((el) => el.getBoundingClientRect().right > 390.5 && !el.closest('[data-axis="inline"]'))
  .slice(0, 14)
  .map((el) => `${el.tagName}.${el.className} r=${Math.round(el.getBoundingClientRect().right)} w=${Math.round(el.getBoundingClientRect().width)} ${el.textContent.slice(0, 30)}`)]))
await browser.close()
