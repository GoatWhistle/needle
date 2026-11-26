import assert from "node:assert/strict"
import { createRequire } from "node:module"

const require = createRequire(new URL("../../../frontend/package.json", import.meta.url))
const { chromium, webkit, expect } = require("@playwright/test")
const base = process.env.NEEDLE_PREVIEW || "http://127.0.0.1:5179"

async function checkSaved(page, touch, reduced) {
  const shop = page.frameLocator('iframe[data-mode="storefront"]')
  const button = shop.locator("#exact-results [data-save]").first()
  const count = shop.locator("#saved-count")
  const toggle = item => touch ? item.tap() : item.click()
  await expect(count).toHaveText("0")
  const original = await button.elementHandle()
  await toggle(button)
  assert.ok(await original.evaluate(el => el.isConnected), "Saving a product replaced its button")
  await expect(button).toHaveAttribute("aria-pressed", "true")
  await expect(count).toHaveText("1")
  const animation = await count.locator("span").evaluate(el => getComputedStyle(el).animationName)
  assert.equal(animation, reduced ? "none" : "kf-count-up")
  await toggle(button)
  await expect(count).toHaveText("0")
  await expect(button).toHaveAttribute("aria-pressed", "false")
  await button.press("Space")
  await expect(button).toBeFocused()
  assert.equal(await button.getAttribute("data-save-motion"), null)
  await expect(count).toHaveText("1")
  await toggle(shop.locator("#saved"))
  const onlyHeart = shop.locator("article[data-id] [data-save]")
  await expect(onlyHeart).toHaveCount(1)
  await onlyHeart.press("Space")
  await expect(count).toHaveText("0")
  await expect(onlyHeart).toHaveCount(0)
  await expect(shop.locator("#saved")).toBeFocused()
  await expect(shop.locator(".proof-empty").first()).toBeVisible()
  await toggle(shop.locator("#saved"))
  await expect(button).toHaveAttribute("aria-pressed", "false")
  await page.reload()
  await expect(count).toHaveText("0")
}

for (const [engine, width] of [[chromium,1440], [webkit,375]]) {
  const browser = await engine.launch()
  try {
    for (const reduced of [false,true]) {
      const touch = width === 375
      const page = await browser.newPage({viewport:{width,height:900},hasTouch:touch,
        colorScheme:reduced ? "dark" : "light", locale:touch ? "ru" : "en",
        reducedMotion:reduced ? "reduce" : "no-preference"})
      const errors = []
      page.on("pageerror", error => errors.push(error.message))
      try {
        await page.goto(base + "/demo")
        await checkSaved(page,touch,reduced)
        assert.deepEqual(errors,[])
        console.log(`Saved feedback, focus and undo verified at ${width}px (reduced motion ${reduced}).`)
      } finally {
        await page.close()
      }
    }
  } finally {
    await browser.close()
  }
}
