import assert from "node:assert/strict"
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { fileURLToPath } from "node:url"

const root = new URL("../../../", import.meta.url)
const require = createRequire(new URL("frontend/package.json", root))
const { chromium } = require("@playwright/test")
const out = new URL("work/design/review/interaction/", root)
mkdirSync(out, { recursive: true })
const copy = (locale, file) => JSON.parse(readFileSync(new URL(`frontend/src/shared/i18n/locales/${locale}/${file}.json`, root), "utf8"))
const ru = copy("ru", "design")
const en = copy("en", "design")
const words = copy("ru", "common")
const english = copy("en", "common")
const browser = await chromium.launch()
const page = await browser.newPage({ locale: "ru", colorScheme: "light", viewport: { width: 1440, height: 900 } })
const checks = []
const errors = []
page.on("pageerror", error => errors.push(error.message))
const check = (label, value) => { assert.ok(value, label); checks.push(label) }
const idle = () => page.waitForFunction(() => !document.documentElement.dataset.preferenceTransition)
const radio = (area, name) => area.getByRole("radio", { name, exact: true })
try {
  await page.addInitScript(() => {
    const start = document.startViewTransition.bind(document)
    const animate = Element.prototype.animate
    window.snapshots = []
    window.reveals = []
    document.startViewTransition = callback => {
      window.snapshots.push(document.documentElement.dataset.preferenceTransition)
      return start(callback)
    }
    Element.prototype.animate = function (frames, options) {
      const animation = animate.call(this, frames, options)
      if (options?.pseudoElement === "::view-transition-new(root)") {
        window.reveals.push({ frames, duration: options.duration })
      }
      return animation
    }
  })
  await page.goto("http://127.0.0.1:5179/design-system")
  const hero = page.locator("figure").first()
  await radio(hero, ru.cover.detail).click()
  await hero.locator("img").evaluate(img => img.decode())
  await page.waitForFunction(() => getComputedStyle(document.querySelector("figure img")).transform.startsWith("matrix(2,"))
  check("product texture zoom", await hero.getByText(ru.cover.track).isVisible())
  const head = page.getByRole("banner")
  await head.getByRole("button", { name: words.theme.dark, exact: true }).click()
  await page.waitForFunction(() => window.reveals.length > 0)
  check("theme reveal is circular and uses its CSS duration", await page.evaluate(() => window.reveals[0].frames.clipPath.every(value => value.startsWith("circle(")) && window.reveals[0].duration === parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--dur-theme-change"))))
  await idle()
  await page.locator("#layout").scrollIntoViewIfNeeded()
  const group = page.getByRole("group", { name: ru.shape.radius })
  await radio(group, ru.measure.dialog).check()
  const anatomy = page.locator("#layout").getByRole("img", {name: ru.cover.alt})
  check("radius control updates the picture geometry", await anatomy.evaluate(img => getComputedStyle(img.parentElement).borderTopLeftRadius === "28px"))
  await radio(group, ru.measure.dialog).focus()
  await page.keyboard.press("ArrowRight")
  check("radius scale works from the keyboard", await radio(group, ru.measure.pill).isChecked())
  await page.getByLabel(ru.shape.query).fill("Linux")
  const station = page.locator("#motion")
  await radio(station, words.language.en).click()
  await page.waitForFunction(() => document.documentElement.lang === "en")
  await idle()
  check("language transitions on the live catalogue", await page.evaluate(() => window.snapshots.includes("locale")))
  check("language keeps condition, framing and radius", await page.getByLabel(en.shape.query).inputValue() === "Linux" && await radio(hero, en.cover.detail).isChecked() && await page.getByRole("group", { name: en.shape.radius }).getByRole("radio", {name: en.measure.pill}).isChecked())
  const stageButton = station.getByRole("button", {name: en.motionLab.show, exact: true})
  await stageButton.click()
  check("disclosure opens", await station.getByText(en.motionLab.detail, {exact:true}).isVisible())
  await station.getByRole("button", {name: en.motionLab.hide}).click()
  await station.getByText(en.motionLab.detail, {exact:true}).waitFor({state:"hidden"})
  await station.getByRole("button", { name: en.motionLab.open, exact: true }).click()
  const dialog = page.getByRole("dialog")
  await dialog.getByRole("textbox").fill("macOS")
  await dialog.getByRole("button", {name: en.done}).click()
  await dialog.waitFor({state:"hidden"})
  check("confirmed condition persists after dialog closes", await station.getByText("macOS", {exact:true}).isVisible())
  const count = await page.evaluate(() => window.snapshots.length)
  await radio(station, english.theme.dark).focus()
  await page.keyboard.press("ArrowLeft")
  await page.waitForFunction(() => document.documentElement.dataset.theme === "light")
  check("keyboard preference skips snapshot", await page.evaluate(() => window.snapshots.length) === count)
  await page.emulateMedia({reducedMotion:"reduce"})
  await radio(station, english.theme.dark).click()
  await page.waitForFunction(() => document.documentElement.dataset.theme === "dark")
  check("reduced motion skips snapshot", await page.evaluate(() => window.snapshots.length) === count)
  await page.emulateMedia({reducedMotion:"no-preference"})
  await page.evaluate(() => Object.defineProperty(document, "startViewTransition", {value: undefined, configurable: true}))
  await radio(station, english.theme.light).click()
  await page.waitForFunction(() => document.documentElement.dataset.theme === "light")
  check("preferences work without View Transitions", await radio(station, english.theme.light).isChecked())
  check("no browser errors", errors.length === 0)
  process.stdout.write(`${checks.length} interaction checks passed\n`)
} finally {
  writeFileSync(fileURLToPath(new URL("checks.json", out)), JSON.stringify({checks, errors}, null, 2))
  await browser.close()
}
