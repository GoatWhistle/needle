import assert from "node:assert/strict"
import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import { createRequire } from "node:module"
import { fileURLToPath, pathToFileURL } from "node:url"

const root = new URL("../../../", import.meta.url)
const require = createRequire(new URL("frontend/package.json", root))
const { chromium } = require("@playwright/test")
const { preview } = await import(pathToFileURL(require.resolve("vite")))
const source = name => readFileSync(new URL(`frontend/public/${name}`, root))
const hash = createHash("sha256").update(source("favicon.svg")).update(source("favicon.ico")).digest("hex").slice(0, 12)
const previewServer = await preview({root: fileURLToPath(new URL("frontend/", root)), preview: {host: "127.0.0.1", port: 0}, logLevel: "error"})
const release = `http://127.0.0.1:${previewServer.httpServer.address().port}`
const dev = "http://127.0.0.1:5179"
const browser = await chromium.launch()
const errors = []
try {
  for (const locale of ["ru", "en"]) for (const colorScheme of ["light", "dark"]) {
    const page = await browser.newPage({locale, colorScheme, viewport: {width: 375, height: 812}, reducedMotion: "reduce"})
    page.on("pageerror", error => errors.push(error.message))
    const dictionary = file => JSON.parse(readFileSync(new URL(`frontend/src/shared/i18n/locales/${locale}/${file}.json`, root)))
    const words = dictionary("design")
    const responsive = dictionary("responsive")
    const common = dictionary("common")
    await page.goto(release)
    await page.getByRole("heading", {name: dictionary("home").title}).waitFor()
    assert.ok(await page.getByRole("textbox").isDisabled())
    await page.goto(release + "/demo")
    await page.getByRole("heading", {name: common.notFound.title}).waitFor()
    assert.equal(await page.locator("iframe").count(), 0)
    for (const origin of [release, dev]) {
      await page.goto(origin + "/design-system#responsive")
      const chapter = page.locator("#responsive")
      await chapter.getByRole("heading", {name: responsive.title}).waitFor()
      for (const mode of ["phone", "tablet", "desktop", "wide"]) {
        await chapter.locator(`input[value="${mode}"]`).check()
        const plan = chapter.locator(`figure[data-size="${mode}"]`)
        await plan.waitFor()
        assert.ok(await plan.isVisible())
      }
      await chapter.getByRole("button", {name: responsive.stateTitle}).click()
      await chapter.getByText(responsive.states.photo.behavior, {exact:true}).waitFor()
      const lib = page.locator("#tokens")
      const input = lib.getByRole("searchbox")
      await input.fill("--surface-base")
      const found = lib.locator("dl > div").filter({hasText: "--surface-base"}).first()
      const color = (await found.locator("dd").innerText()).trim().toLowerCase().replace(/^#([0-9a-f])([0-9a-f])([0-9a-f])$/, "#$1$1$2$2$3$3")
      assert.equal(color, colorScheme === "dark" ? "#111111" : "#ffffff")
      await input.fill("no-such-needle-token")
      assert.equal(await lib.getByRole("status").innerText(), words.library.empty)
      const css = await (await page.request.get(origin + "/design/tokens.css")).text()
      assert.ok(css.includes("--radius-xl") && css.includes("@keyframes") && css.includes("prefers-reduced-motion"))
      const json = await (await page.request.get(origin + "/design/tokens.json")).json()
      assert.ok(json.some(entry => entry.selector.includes('data-theme="dark"') && entry.values["--surface-base"] === "var(--carbon)"))
      assert.ok(json.some(entry => entry.media.some(q => q.includes("prefers-reduced-motion")) && entry.values["--dur-theme-change"] === "1ms"))
      const href = await page.locator('link[rel="icon"][type="image/svg+xml"]').getAttribute("href")
      assert.equal(href, "/favicon.svg?v=" + hash)
      const tab = await page.request.get(origin + href)
      assert.ok(tab.ok() && (await tab.body()).equals(source("favicon.svg")))
      await page.locator("#feedback").getByRole("link", {name: words.missingLink}).click()
      await page.getByRole("heading", {name: common.notFound.title}).waitFor()
      assert.equal(await page.locator("bdi").innerText(), "/design-system/example/404")
      await page.getByRole("link", {name: common.notFound.back}).click()
      await page.waitForURL("**/design-system#feedback")
      await page.waitForFunction(() => document.activeElement?.id === "feedback")
    }
    await page.goto(dev + "/demo")
    const shop = page.frameLocator("iframe")
    await shop.locator("#exact-results .product-card").first().waitFor()
    for (const width of [320, 375, 768, 1024, 1199, 1200, 1440, 1920, 2560]) {
      await page.setViewportSize({width, height: 900})
      const html = shop.locator("html")
      assert.ok(await html.evaluate(e => e.scrollWidth <= innerWidth))
      const cards = shop.locator("#exact-results .product-card")
      const areas = await cards.evaluateAll(nodes => nodes.map(node => node.getBoundingClientRect().toJSON()))
      assert.ok(areas.length > 0 && areas.every(r => r.width > 0 && r.x >= 0 && r.right <= width + 1))
      if (width >= 1024) {
        const filters = await shop.locator("#sidebar").boundingBox()
        const listing = await shop.locator(".listing").boundingBox()
        assert.ok(filters && filters.x + filters.width <= listing.x)
      }
    }
    const products = JSON.parse(readFileSync(new URL("work/design/software/data.json",root),"utf8"))
    await shop.locator("#clear-query").click()
    await shop.locator("#sort-trigger").click()
    await shop.getByRole("option",{name:await shop.locator('#sort option[value="price"]').textContent()}).click()
    const visibleIds = await shop.locator("#exact-results .product-card").evaluateAll(nodes => nodes.map(n=>n.dataset.id))
    const prices = visibleIds.map(id => products.find(product => product.id === id).priceFrom ?? Infinity)
    assert.ok(prices.length === products.length && prices.every((price,index)=>index===0 || prices[index-1] <= price))
    await page.setViewportSize({width: 375, height: 812})
    const query = shop.locator("#query-input")
    await query.fill("Dr.Web")
    await shop.getByRole("listbox").waitFor()
    await query.press("Escape")
    assert.equal(await query.getAttribute("aria-expanded"), "false")
    const filters = shop.locator("#show-filters")
    await filters.click()
    await shop.locator("#filter-dialog[open]").waitFor()
    await page.keyboard.press("Escape")
    assert.ok(await filters.evaluate(node => node === document.activeElement))
    await page.close()
  }
  assert.deepEqual(errors, [])
  process.stdout.write("Responsive layouts, token exports, tab icon, 404 recovery and shopping controls passed in RU/EN, light/dark, dev and release.\n")
} finally {
  await browser.close()
  await previewServer.close()
}
