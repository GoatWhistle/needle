import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const base = process.env.BASE_URL ?? "http://127.0.0.1:8081"
const out = new URL(`./${process.argv[2] ?? "before"}/`, import.meta.url).pathname
const browser = await chromium.launch()
for (const width of [1440, 390]) {
  const page = await browser.newPage({ viewport: { width, height: width === 390 ? 844 : 900 } })
  const calls = []
  page.on("response", (r) => r.url().includes("/api/v1/suggest") && calls.push(`${r.status()} ${decodeURIComponent(r.url())}`))
  await page.goto(`${base}/search`, { waitUntil: "networkidle" })
  const box = page.getByRole("combobox").first()
  await box.click()
  await box.pressSequentially("антив", { delay: 80 })
  await page.waitForTimeout(1500)
  const state = await page.evaluate(() => {
    const input = document.querySelector('[role="combobox"]')
    const list = document.querySelector('[role="listbox"]')
    const r = list?.getBoundingClientRect()
    const hit = r && r.height ? document.elementFromPoint(r.left + r.width / 2, r.top + 20) : null
    return {
      expanded: input?.getAttribute("aria-expanded"),
      hidden: list?.hidden,
      options: list?.querySelectorAll('[role="option"]').length,
      rect: r && { x: r.x, y: r.y, w: r.width, h: r.height },
      covered: hit ? !list.contains(hit) && hit.className : null,
    }
  })
  console.log(width, calls, state)
  await page.screenshot({ path: `${out}suggest-${width}.png` })
  await page.close()
}
await browser.close()
