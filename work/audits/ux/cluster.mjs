import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
await page.addInitScript(() => {
  localStorage.setItem("app-locale", "ru")
  localStorage.setItem("needle.use-model", "false")
})
await page.route("**/api/v1/analysis", (r) => r.fulfill({ json: { clusters: 1, checked: 1, created: 0, steps: [] } }))
page.on("request", (r) => r.url().includes("/analysis") && console.log(r.method(), r.url(), r.postData()))
await page.goto("http://127.0.0.1:8081/staff", { waitUntil: "networkidle" })
const row = page.getByRole("row").filter({ has: page.getByRole("link", { name: "skaner-vs", exact: true }) })
console.log("rows", await row.count(), "boxes", await row.getByRole("checkbox").count())
try {
  await row.getByRole("checkbox").check({ timeout: 5000 })
  await page.getByRole("button", { name: "Разобрать аналитиком" }).click({ timeout: 5000 })
} catch (error) {
  console.log(error.message.slice(0, 1500))
}
await page.waitForTimeout(1500)
await browser.close()
