import { readFile, writeFile } from "node:fs/promises"
import { gunzipSync } from "node:zlib"
import { chromium } from "@playwright/test"

const [baseUrl, samplePath, apiRunPath, outputPath] = process.argv.slice(2)
if (!baseUrl || !samplePath || !apiRunPath || !outputPath) {
  throw new Error("Usage: node scripts/measureSearchV4.mjs URL LABELS API_RUN OUTPUT")
}

const labels = JSON.parse(await readFile(samplePath, "utf8"))
const archive = await readFile(apiRunPath)
const apiRun = JSON.parse(apiRunPath.endsWith(".gz") ? gunzipSync(archive) : archive)
const queries = new Map(labels.queries.map((row) => [row.id, row.query]))
const samples = []
const browser = await chromium.launch({ channel: "chrome" })

try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 900 },
    colorScheme: "light",
    locale: "ru-RU",
  })
  await page.addInitScript(() => {
    localStorage.setItem("needle.use-model", "false")
    document.addEventListener("submit", () => performance.mark("v4-submit"), true)
  })
  await page.route("**/api/v1/search", async (route) => {
    const request = route.request()
    const input = request.postDataJSON()
    if (input.use_model !== false || input.customer_id) throw new Error("Unexpected buyer mode")
    const url = request.url().replace(/\/search$/, "/evaluation/search")
    await route.continue({ url })
  })
  await page.goto(new URL("/search", baseUrl).href)
  await page.locator("search [role=combobox]").waitFor()

  async function search(query) {
    const searchBox = page.locator("search [role=combobox]")
    await searchBox.fill(query)
    const response = page.waitForResponse(
      (candidate) =>
        candidate.request().method() === "POST" &&
        candidate.request().postDataJSON()?.query === query,
    )
    await page.locator("search button[type=submit]").click()
    const completed = await response
    if (!completed.ok()) throw new Error(`HTTP ${completed.status()} for a measured row`)
    const result = await completed.json()
    const hasProducts = result.groups.some((group) => group.products.length > 0)
    const results = page.locator("[data-reveal]:has(#search-query)")
    const firstView = hasProducts
      ? results.getByRole("article").first()
      : results.locator(":scope > [data-motion=fade] p").first()
    await firstView.waitFor({ state: "visible" })
    const firstRenderMs = await page.evaluate(
      () =>
        new Promise((resolve) => {
          requestAnimationFrame(() =>
            requestAnimationFrame(() => {
              const submit = performance.getEntriesByName("v4-submit", "mark").at(-1)
              if (!submit) throw new Error("Search was not submitted by the form")
              resolve(Math.round((performance.now() - submit.startTime) * 100) / 100)
            }),
          )
        }),
    )
    return { first_render_ms: firstRenderMs, first_view: hasProducts ? "product" : "empty" }
  }

  await search(apiRun.warm_up)
  for (let pass = 0; pass < 3; pass += 1) {
    for (const id of apiRun.pass_order) {
      const query = queries.get(id)
      if (!query) throw new Error(`Missing browser case: ${id}`)
      samples.push({ id, pass, ...(await search(query)) })
    }
  }
  const elapsed = samples.map((sample) => sample.first_render_ms).sort((a, b) => a - b)
  const middle = Math.floor(elapsed.length / 2)
  const median =
    elapsed.length % 2 === 0 ? (elapsed[middle - 1] + elapsed[middle]) / 2 : elapsed[middle]
  const report = {
    date: new Date().toISOString(),
    sample_sha256: apiRun.sample_sha256,
    browser: `Chrome ${browser.version()}`,
    viewport: page.viewportSize(),
    language: "ru",
    theme: "light",
    profile: "anonymous",
    model: "off",
    median_ms: median,
    p95_ms: elapsed[Math.ceil(elapsed.length * 0.95) - 1],
    samples,
  }
  await writeFile(outputPath, `${JSON.stringify(report, null, 2)}\n`, { flag: "wx" })
} finally {
  await browser.close()
}
