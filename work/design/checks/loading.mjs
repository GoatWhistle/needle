import assert from "node:assert/strict"
import { createRequire } from "node:module"
import { readFileSync } from "node:fs"

const root = new URL("../../../", import.meta.url)
const require = createRequire(new URL("frontend/package.json", root))
const { chromium, webkit, expect } = require("@playwright/test")
const base = process.env.NEEDLE_PREVIEW || "http://127.0.0.1:5179"
const documentRequest = /\/__design\/(?:storefront(?:\.html)?|commerce)(?:\?|$)/

async function checkLoading(page, words) {
  let release
  const held = new Promise(resolve => { release = resolve })
  await page.route(documentRequest, async route => {
    await held
    await route.fulfill({ status: 503, contentType: "text/html", body: "<!doctype html><title>503</title>" })
  }, { times: 1 })
  const pending = page.getByRole("progressbar", { name: words.catalogueLoading })
  try {
    await page.goto(base + "/demo", { waitUntil: "domcontentloaded" })
    await expect(pending).toBeAttached()
    assert.equal(await pending.getAttribute("value"), null)
    await expect(page.getByText(words.catalogueLoading, { exact: true })).toBeVisible()
  } finally {
    release()
  }
  await expect(pending).toHaveCount(0)
  await page.getByRole("alert").getByRole("button").click()
  const frame = page.frameLocator('iframe[data-mode="storefront"]')
  await expect(frame.locator("#query-input")).toBeVisible()
  await expect(page.locator("iframe")).toHaveAttribute("aria-busy", "false")
  await expect(pending).toHaveCount(0)
  return frame
}

async function checkGuide(page, words, reduced) {
  await page.goto(base + "/design-system#feedback")
  const feedback = page.locator("#feedback")
  const example = feedback.getByRole("progressbar", { name: words.fileProgressExample })
  await expect(example).toHaveAttribute("max", "1")
  await expect(example).toHaveAttribute("value", "0.64")
  const fill = feedback.locator('[data-indeterminate="true"]')
  assert.equal(await fill.evaluate(el => getComputedStyle(el).animationName === "none"), reduced)
  for (const axis of ["block", "inline"]) {
    const area = page.locator(`#browser [data-axis="${axis}"]`)
    await area.focus()
    await area.press(axis === "block" ? "ArrowDown" : "ArrowRight")
    await expect.poll(() => area.evaluate((el, axis) => axis === "block" ? el.scrollTop : el.scrollLeft, axis)).toBeGreaterThan(0)
  }
}

for (const [engine, width] of [[chromium, 1440], [webkit, 375]]) {
  const browser = await engine.launch(engine === chromium ? {ignoreDefaultArgs:["--hide-scrollbars"]} : {})
  try {
    for (const colorScheme of ["light", "dark"]) {
      const locale = (width === 375) === (colorScheme === "light") ? "ru" : "en"
      const words = JSON.parse(readFileSync(new URL(`frontend/src/shared/i18n/locales/${locale}/design.json`, root), "utf8"))
      const reduced = colorScheme === "dark"
      const page = await browser.newPage({viewport:{width, height:800}, hasTouch:width === 375, locale, colorScheme, reducedMotion:reduced ? "reduce" : "no-preference"})
      try {
        const frame = await checkLoading(page, words)
        if (engine === chromium) {
          const widthOfBar = await frame.locator("html").evaluate(el => getComputedStyle(el, "::-webkit-scrollbar").width)
          assert.equal(widthOfBar, "12px")
        }
        await checkGuide(page, words, reduced)
      } finally {
        await page.close()
      }
      console.log(`Loading, retry, examples and keyboard scrolling passed at ${width}px in ${colorScheme} (${locale}).`)
    }
  } finally {
    await browser.close()
  }
}
