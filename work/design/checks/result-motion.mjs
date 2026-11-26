import assert from "node:assert/strict"
import { createRequire } from "node:module"

const require = createRequire(new URL("../../../frontend/package.json", import.meta.url))
const { chromium } = require("@playwright/test")
const base = process.env.NEEDLE_PREVIEW || "http://127.0.0.1:5179"
const browser = await chromium.launch()
const errors = []

async function open(mode) {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 1500 },
    reducedMotion: mode === "reduced" ? "reduce" : "no-preference",
  })
  page.on("pageerror", error => errors.push(error.message))
  await page.addInitScript(mode => {
    window.resultAnimations = []
    const animate = Element.prototype.animate
    if (mode === "unavailable") {
      Element.prototype.animate = undefined
      return
    }
    Element.prototype.animate = function (frames, options) {
      const ghost = this.classList.contains("result-motion-ghost")
      const pulse = this.classList.contains("result-match-pulse")
      if (ghost || pulse || this.matches("article[data-id], #conditions [data-remove]")) {
        window.resultAnimations.push({
          card: this.dataset.id, chip: this.dataset.remove, ghost,
          fact: pulse ? this.parentElement.dataset.match : null,
          start: frames[0]?.transform, fromOpacity: frames[0]?.opacity, duration: options.duration,
          removedChip: ghost && this.classList.contains("condition-chip"),
          decorative: ghost && this.inert && this.getAttribute("aria-hidden") === "true",
        })
      }
      return animate.call(this, frames, options)
    }
  }, mode)
  await page.goto(base + "/__design/storefront")
  await page.locator('#conditions [data-remove="platform"]').waitFor()
  return page
}

try {
  const page = await open("normal")
  const platform = page.locator('#conditions [data-remove="platform"]')
  const query = page.locator("#query-input")
  const original = await query.inputValue()
  const promoted = await page.locator("#alternative-results article").first().getAttribute("data-id")
  await platform.click()
  assert.ok(await page.locator(`#exact-results article[data-id="${promoted}"]`).count())
  const calls = await page.evaluate(() => window.resultAnimations.splice(0))
  assert.ok(calls.some(call => call.card === promoted && call.start.startsWith("translate(")), "same card travels between groups")
  assert.ok(calls.some(call => call.removedChip && call.decorative), "the removed condition exits without accepting input")
  const exit = await page.evaluate(() => parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--dur-fast-exit")))
  assert.ok(calls.every(call => call.ghost ? call.duration === exit : call.duration >= 150 && call.duration <= 250), "exits are shorter than entries and moves")

  await query.fill(original)
  await page.locator('#query-form [type="submit"]').click()
  const entered = await page.evaluate(() => window.resultAnimations.splice(0))
  assert.ok(entered.some(call => call.chip === "platform"), "newly parsed chip enters")
  assert.ok(entered.some(call => call.fact === "platform"), "matching platform receives feedback")
  assert.ok(entered.every(call => !call.chip || call.chip === "platform" || call.fromOpacity == null), "retained chips can move without repeating their entrance")

  const rapid = await page.evaluate(() => {
    const save = document.querySelector("#saved")
    const activate = () => save.dispatchEvent(new MouseEvent("click", { bubbles: true, detail: 1 }))
    activate()
    const immediate = document.querySelectorAll("article[data-id]").length
    const exits = [...document.querySelectorAll(".result-motion-ghost")]
    const safe = exits.every(el => el.inert && !el.querySelector("[id], [data-save], [data-detail]") &&
      getComputedStyle(el).pointerEvents === "none")
    activate()
    return { immediate, exits: exits.length, safe, remaining: exits.filter(el => el.isConnected).length,
      restored: document.querySelectorAll("article[data-id]").length }
  })
  assert.equal(rapid.immediate, 0)
  assert.ok(rapid.exits > 0 && rapid.safe)
  assert.equal(rapid.remaining, 0)
  assert.ok(rapid.restored > 0)

  const focus = await page.evaluate(() => {
    const title = document.querySelector("article h3 [data-detail]")
    const id = title.dataset.detail
    title.focus()
    let runs = 0
    const returned = withResultMotion(() => { runs++; renderResults(); return 17 })
    return { runs, returned, restored: document.activeElement.matches("h3 [data-detail]") && document.activeElement.dataset.detail === id }
  })
  assert.deepEqual(focus, { runs: 1, returned: 17, restored: true })
  await page.close()

  for (const mode of ["keyboard", "reduced", "unavailable"]) {
    const fallback = await open(mode)
    const chip = fallback.locator('#conditions [data-remove="platform"]')
    if (mode === "keyboard") await chip.press("Enter")
    else await chip.click()
    assert.ok(await fallback.locator(`#exact-results article[data-id="${promoted}"]`).count(), mode)
    assert.equal(await fallback.locator(".result-motion-ghost, .result-match-pulse").count(), 0, mode)
    assert.deepEqual(await fallback.evaluate(() => window.resultAnimations), [], mode)
    await fallback.close()
  }
  assert.deepEqual(errors, [])
  process.stdout.write("Result transitions, promotion, chips, focus, interruption and motion fallbacks passed.\n")
} finally {
  await browser.close()
}
