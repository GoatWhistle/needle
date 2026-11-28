import { mkdirSync } from "node:fs"
import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const base = process.env.BASE_URL ?? "http://127.0.0.1:8081"
const out = new URL(`./${process.argv[2] ?? "before"}/`, import.meta.url).pathname
const demo = process.argv.includes("--demo")
mkdirSync(out, { recursive: true })

const routes = {
  home: "/search",
  antivirus: `/search?${new URLSearchParams({ q: "антивирус для 50 компьютеров" })}`,
  office: `/search?${new URLSearchParams({ q: "замена microsoft office" })}`,
  catalog: "/search?view=catalog",
  "staff-overview": "/staff",
  "staff-analyst": "/staff#staff-analyst",
}

const browser = await chromium.launch()
const report = []
for (const [width, height] of [[1440, 900], [390, 844]]) {
  for (const theme of ["dark", "light"]) {
    const context = await browser.newContext({ viewport: { width, height }, reducedMotion: "reduce" })
    await context.addInitScript(
      ([theme, demo]) => {
        localStorage.setItem("app-theme", theme)
        localStorage.setItem("app-locale", "ru")
        localStorage.setItem("needle.use-model", "false")
        localStorage.setItem("needle.demo-layer", demo)
      },
      [theme, String(demo)],
    )
    const page = await context.newPage()
    for (const [name, path] of Object.entries(routes)) {
      await page.goto(base + path, { waitUntil: "networkidle" })
      await page.waitForTimeout(700)
      const stem = `${out}${name}-${width}-${theme}`
      await page.screenshot({ path: `${stem}.png` })
      await page.screenshot({ path: `${stem}-full.png`, fullPage: true })
      const rows = await page.evaluate(() => {
        const boxes = [...document.querySelectorAll("[data-result-row], [data-search-results] article")]
        return boxes.filter((box) => {
          const r = box.getBoundingClientRect()
          return r.height > 0 && r.top >= 0 && r.bottom <= window.innerHeight
        }).length
      })
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      )
      report.push({ name, width, theme, rows, overflow })
    }
    await context.close()
  }
}
await browser.close()
console.table(report)
