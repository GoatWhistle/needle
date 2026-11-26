import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { createRequire } from "node:module"

const require = createRequire(new URL("../../../frontend/package.json", import.meta.url))
const { chromium, expect } = require("@playwright/test")
const base = process.env.NEEDLE_PREVIEW || "http://127.0.0.1:5179"
const copy = (lang, name) => JSON.parse(readFileSync(new URL(
  `../../../frontend/src/shared/i18n/locales/${lang}/${name}.json`, import.meta.url
)))
const browser = await chromium.launch()
const errors = []

function expectState(element, name, value) {
  return expect(element).toHaveAttribute(name, value)
}

try {
  for (const [locale, colorScheme, width, reducedMotion] of [
    ["ru", "light", 1440, "no-preference"], ["en", "dark", 375, "reduce"]
  ]) {
    const page = await browser.newPage({ locale, colorScheme, reducedMotion, viewport: {width, height: 812} })
    page.on("pageerror", e => errors.push(e.message))
    const words = copy(locale, "design")
    await page.goto(base + "/design-system")
    const plate = page.locator("figure").first()
    const model = plate.locator("needle-disc[data-ready]")
    await model.waitFor()
    const home = await model.getAttribute("data-angle")
    await expectState(model, "data-split", "1.000")
    await plate.getByRole("button", {name:words.inspector.assemble}).click()
    await expectState(model, "data-split", "0.000")
    await plate.getByRole("button", {name:words.inspector.rotate}).click()
    await model.press("ArrowUp")
    await expect(model).not.toHaveAttribute("data-angle", home)
    const assemble = plate.getByRole("button", {name:words.inspector.explode})
    await assemble.focus()
    await assemble.press("Enter")
    assert.ok(await model.evaluate(el => !el.transition))
    await model.press("Home")
    await expectState(model, "data-angle", home)
    const next = locale === "ru" ? "en" : "ru"
    await plate.getByRole("button", {name:words.inspector.rotate}).click()
    await expect(model).not.toHaveAttribute("data-angle", home)
    const angle = await model.getAttribute("data-angle")
    await page.getByRole("banner").getByRole("button").first().click()
    await expectState(model, "aria-label", copy(next,"design").inspector.access)
    await expectState(model, "data-angle", angle)
    await expectState(model, "data-split", "1.000")
    await plate.getByRole("radio", {name:copy(next,"design").cover.detail}).check()
    assert.ok(await plate.getByText(copy(next,"design").cover.track).isVisible())
    await page.goto(base + "/demo")
    const shop = page.frameLocator("iframe")
    await shop.locator("#catalogue .product-card").first().waitFor()
    await shop.locator("html").evaluate(() => {
      window.photoSnapshots = []
      const start = document.startViewTransition.bind(document)
      document.startViewTransition = update => {
        const transition = start(update)
        if (document.documentElement.hasAttribute("data-transfer"))
          transition.ready.then(() => {
            window.photoSnapshots.push(document.getAnimations().some(animation =>
              animation.effect?.pseudoElement?.includes("licence-art") ||
              animation.animationName?.includes("licence-art")))
          }, () => window.photoSnapshots.push(false))
        return transition
      }
    })
    const opener = shop.locator(".product-card h3 [data-detail]").first()
    await opener.click()
    await shop.locator("dialog#product-details[open]").waitFor()
    await shop.locator("html[data-transfer]").waitFor({state:"detached"})
    await shop.locator("#product-details [data-close]").first().click()
    await shop.locator("dialog#product-details[open]").waitFor({state:"hidden"})
    await shop.locator("html[data-transfer]").waitFor({state:"detached"})
    assert.ok(await opener.evaluate(el => el === document.activeElement))
    assert.deepEqual(await shop.locator("html").evaluate(() => window.photoSnapshots),
      reducedMotion === "reduce" ? [] : [true, true])
    await opener.focus()
    await opener.press("Enter")
    await shop.locator("dialog#product-details[open]").waitFor()
    await page.keyboard.press("Escape")
    assert.ok(await opener.evaluate(el => el === document.activeElement))
    await page.close()
  }
  const page = await browser.newPage()
  await page.route("**/design/inspector/disc.js", route => route.abort())
  await page.goto(base + "/design-system")
  const container = page.locator("figure").first()
  const image = container.locator("img").first()
  await image.evaluate(img => img.decode())
  assert.ok(await image.isVisible())
  assert.ok((await image.getAttribute("src")).endsWith("optical-disc.webp"))
  assert.ok(await container.locator("needle-disc").isHidden())
  assert.deepEqual(errors, [])
  process.stdout.write("Disc controls, fallback, locale persistence and product photo transitions passed.\n")
} finally {
  await browser.close()
}
