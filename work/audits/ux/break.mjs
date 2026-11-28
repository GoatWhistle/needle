import { mkdirSync, writeFileSync } from "node:fs"
import { chromium } from "../../../frontend/node_modules/@playwright/test/index.mjs"

const base = process.env.BASE_URL ?? "http://127.0.0.1:8081"
const out = new URL(`./${process.argv[2] ?? "break"}/`, import.meta.url).pathname
mkdirSync(out, { recursive: true })
const long = "Сверхдлинноеназваниепродуктабезпробелов".repeat(3)
const words = "Enterprise Security Suite for Distributed Branch Offices ".repeat(4)

const product = (id, extra = {}) => ({
  family_id: id, name: id % 2 ? long : words, vendor: long, vendor_slug: "v", category_id: 1,
  category: "Антивирусы", product_type: "software", position_id: id, position_name: words + long,
  attributes: { "Срок действия": [long], "Тип лицензии": [words] },
  price_kopecks: id === 3 ? 0 : 99999999999999, old_price_kopecks: 0, min_price_kopecks: 1,
  available: true, url: id === 3 ? "" : "https://store.softline.ru/x", picture_url: null,
  variant_count: 999999, verdict: "exact", role: "exact",
  constraint_checks: [
    { field: "device", state: "verified", evidence: long },
    { field: "user", state: "unknown" },
    { field: "purchase", state: "mismatch" },
  ],
  ...extra,
})
const answer = (products, blocks = []) => ({
  search_id: "s", session_id: "b", query: long, engine: "smart", ambiguous: false,
  first_category: null, category_vendor: null, corrected_query: { text: long, kind: "layout" },
  intent: { normalized: long, vendor: null, family_id: null, category_id: null, attributes: [], confidence: 1,
    constraints: { purchase: [], capacity: [{ minimum: 1000000000, unit: "device", source: "x" }] } },
  trace: {}, available_count: products.length,
  groups: [{ label: "results", category_id: null, shortfall: 0, products }], blocks,
})
const metrics = (rows) => ({
  searches: rows ? 1000000000 : 0, empty: rows ? 999999999 : 0, shortfalls: 0,
  shortfalls_measured: rows ? 1000000000 : 0, failures_measured: rows ? 1000000000 : 0,
  failed: rows ? 1000000000 : 0, reformulations: 0, abandoned_failures: 0, orders: 0,
  top_queries: Array.from({ length: rows }, (_, i) => ({ query: i ? `q${i}` : long, count: 1000000000 })),
  failures: [],
  measurements: { p50_ms: rows ? 999999999 : null, p95_ms: rows ? 999999999 : null, latency_measured: 0,
    model_searches: 0, model_measured: 0, cost_per_thousand_rub: rows ? 999999999 : null, cost_measured: 0,
    absent_searches: 0,
    clusters: Array.from({ length: rows }, (_, i) => ({ key: `k${i}`, query: i ? `q${i}` : long, count: 1000000000, absent: i % 2 === 0 })) },
})

const cases = {
  "results-long": { path: "/search?q=x", search: answer([product(1), product(2), product(3)], [
    { kind: "unverified", reason: words, products: [product(4)] },
    { kind: "complements", reason: long, products: [product(5), product(6)] },
  ]) },
  "comparison-long": {
    path: "/search?q=x&demo=1",
    search: answer([product(1), product(2)]),
    baseline: answer([product(3), product(4), product(5, { name: "王秀英", category: words })]),
  },
  "results-one": { path: "/search?q=x", search: answer([product(1)]) },
  "results-empty": { path: "/search?q=x", search: answer([]) },
  "results-error": { path: "/search?q=x", fail: "**/api/v1/search" },
  "staff-long": { path: "/staff", metrics: metrics(30) },
  "staff-empty": { path: "/staff", metrics: metrics(0) },
  "staff-error": { path: "/staff", fail: "**/api/v1/metrics?**" },
}
const browser = await chromium.launch()
const report = []
for (const [name, spec] of Object.entries(cases)) {
  for (const width of [375, 1440]) {
    const page = await browser.newPage({ viewport: { width, height: width === 375 ? 812 : 900 }, reducedMotion: "reduce" })
    await page.addInitScript(() => {
      localStorage.setItem("app-locale", "ru")
      localStorage.setItem("app-theme", "dark")
    })
    const errors = []
    page.on("pageerror", (e) => errors.push(e.message))
    if (spec.search) await page.route("**/api/v1/search", (r) => r.fulfill({ json: spec.search }))
    if (spec.baseline) await page.route("**/api/v1/evaluation/search", (r) => r.fulfill({ json: spec.baseline }))
    if (spec.metrics) await page.route("**/api/v1/metrics?**", (r) => r.fulfill({ json: spec.metrics }))
    if (spec.fail) await page.route(spec.fail, (r) => r.fulfill({ status: 503, json: { code: "server_unavailable" } }))
    await page.goto(base + spec.path)
    await page.waitForTimeout(name.endsWith("error") ? 6000 : 1800)
    const toggle = page.getByRole("button", { name: /Нужно уточнить/ })
    if ((await toggle.count()) && (await toggle.getAttribute("aria-expanded")) !== "true") await toggle.click()
    if (spec.baseline) {
      await page.getByRole("button", { name: /Сравнить с BM25/ }).click()
      await page.getByRole("heading", { name: "BM25", exact: true }).waitFor()
    }
    await page.waitForTimeout(400)
    await page.screenshot({ path: `${out}${name}-${width}.png`, fullPage: true })
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    if (overflow) console.log(name, await page.evaluate(() => [...document.querySelectorAll("body *")]
      .filter((el) => el.getBoundingClientRect().right > document.documentElement.clientWidth + 1)
      .slice(0, 12).map((el) => `${el.tagName}.${el.className} ${Math.round(el.getBoundingClientRect().width)}`)))
    report.push({ name, width, overflow, errors: errors.join("; ") })
    await page.close()
  }
}
await browser.close()
console.table(report)
writeFileSync(`${out}geometry.json`, JSON.stringify(report, null, 2) + "\n")
