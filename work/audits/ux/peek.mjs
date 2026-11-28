import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const base = process.env.BASE_URL ?? "http://127.0.0.1:8081"
const [path = "/search", name = "peek", width = "1440", theme = "dark", demo = "false", full = ""] = process.argv.slice(2)
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: Number(width), height: Number(width) < 700 ? 844 : 900 } })
await page.addInitScript(([theme, demo]) => {
  localStorage.setItem("app-theme", theme)
  localStorage.setItem("app-locale", "ru")
  localStorage.setItem("needle.use-model", "false")
  localStorage.setItem("needle.demo-layer", demo)
}, [theme, demo])
const errors = []
page.on("console", (m) => m.type() === "error" && errors.push(m.text()))
page.on("pageerror", (e) => errors.push(e.message))
await page.goto(base + path, { waitUntil: "load" })
await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {})
await page.waitForTimeout(900)
await page.screenshot({ path: `/tmp-out/${name}.png`.replace("/tmp-out", process.env.OUT), fullPage: Boolean(full) })
console.log(await page.evaluate(() => ({
  rows: [...document.querySelectorAll("[data-result-row]")].map((el) => { const r = el.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.height), r.bottom <= innerHeight] }),
  overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
})), errors)
await browser.close()
