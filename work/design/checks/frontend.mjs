import assert from "node:assert/strict"
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { dirname, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../../..")
const require = createRequire(join(root, "frontend/package.json"))
const { chromium } = require("@playwright/test")
const AxeBuilder = require("@axe-core/playwright").default
const out = join(root, "work/design/review/unified")
mkdirSync(out, { recursive: true })
const browser = await chromium.launch()
const report = { matrix: [], axe: [], checks: [], errors: [] }
const check = (name, condition) => { assert.ok(condition, name); report.checks.push(name) }
try {
  for (const locale of ["ru", "en"]) for (const theme of ["light", "dark"]) {
    const copy = JSON.parse(readFileSync(join(root, `frontend/src/shared/i18n/locales/${locale}/design.json`), "utf8"))
    const common = JSON.parse(readFileSync(join(root, `frontend/src/shared/i18n/locales/${locale}/common.json`), "utf8"))
    const context = await browser.newContext({ locale, reducedMotion: "reduce", viewport: { width: 1440, height: 1000 } })
    await context.addInitScript(({ locale, theme }) => {
      localStorage.setItem("app-locale", locale)
      localStorage.setItem("app-theme", theme)
    }, { locale, theme })
    const page = await context.newPage()
    page.on("pageerror", error => report.errors.push(error.message))
    await page.goto("http://127.0.0.1:5179/design-system")
    await page.getByRole("heading", { level: 1, name: copy.title }).waitFor()
    await page.evaluate(() => document.fonts.ready)
    check(`${locale}/${theme} local Onest`, await page.evaluate(() => document.fonts.check('16px "Onest"')))
    const catalogue = page.getByRole("navigation", { name: copy.chapters.navigation })
    const specimen = page.frameLocator("#commerce iframe")
    await specimen.locator("#query-input").waitFor()
    check(`${locale}/${theme} one catalogue index`, await catalogue.getByRole("link").count() === 14 && await catalogue.locator('a[href="#responsive"], a[href="#tokens"]').count() === 2 && await specimen.locator('nav a[href="#layout"], nav a[href="#motion"]').count() === 0)
    check(`${locale}/${theme} linked specimen settings`, await specimen.locator("html").getAttribute("lang") === locale && await specimen.locator("html").getAttribute("data-theme") === theme)
    for (const width of [320, 375, 768, 1024, 1440, 1920, 2560]) {
      await page.setViewportSize({ width, height: 1000 })
      const geometry = await page.evaluate(() => ({ width: innerWidth, scroll: document.documentElement.scrollWidth, theme: document.documentElement.dataset.theme, locale: document.documentElement.lang }))
      check(`${locale}/${theme}/${width} geometry`, geometry.scroll <= width && geometry.theme === theme && geometry.locale === locale)
      report.matrix.push({ locale, theme, width, overflow: geometry.scroll > width })
      if ([375, 1440].includes(width)) {
        await page.screenshot({ path: join(out, `${locale}-${theme}-${width}.png`) })
        await catalogue.getByRole("link", { name: copy.chapters.layout }).click()
        check(`${locale}/${theme}/${width} layout index link`, new URL(page.url()).hash === "#layout")
        await page.screenshot({ path: join(out, `${locale}-${theme}-${width}-layout.png`) })
        await page.evaluate(() => scrollTo(0, 0))
      }
    }
    await page.setViewportSize({ width: 375, height: 900 })
    const axe = await new AxeBuilder({ page }).analyze()
    report.axe.push({ locale, theme, violations: axe.violations.map(item => ({ id: item.id, impact: item.impact, nodes: item.nodes.map(node => ({ target: node.target, summary: node.failureSummary })) })) })
    check(`${locale}/${theme} axe`, axe.violations.length === 0)
    const scale = page.locator("#layout").getByText("--space-80", { exact: true }).locator("../..")
    check(`${locale}/${theme} live space specimen`, await scale.locator('[aria-hidden="true"]').evaluate(bar => bar.getBoundingClientRect().width === Number.parseFloat(getComputedStyle(bar).getPropertyValue("--space-80"))))
    const radius = page.locator("#layout").getByText("--radius-xl", { exact: true }).locator("..")
    check(`${locale}/${theme} live radius specimen`, await radius.locator('[aria-hidden="true"]').evaluate(shape => getComputedStyle(shape).borderTopLeftRadius === getComputedStyle(shape).getPropertyValue("--radius-xl").trim()))
    const scrolling = page.getByRole("region", { name: copy.behavior.horizontal })
    await scrolling.focus()
    await page.keyboard.press("ArrowRight")
    await page.waitForFunction(node => node.scrollLeft > 0, await scrolling.elementHandle(), { timeout: 3000 })
    check(`${locale}/${theme} keyboard scrolling`, await scrolling.evaluate(node => node.scrollLeft > 0))
    await page.getByRole("radio", { name: copy.assets.story }).check()
    const story = page.locator(`#assets img[src$="story-${locale}-${theme}.png"]`)
    await story.scrollIntoViewIfNeeded()
    await story.evaluate(node => node.decode())
    check(`${locale}/${theme} story export`, await story.evaluate(node => node.naturalWidth === 1080 && node.naturalHeight === 1920))
    const conditions = specimen.locator("#conditions [data-remove]")
    const before = await conditions.count()
    await conditions.first().click()
    const after = await conditions.evaluateAll(nodes => nodes.map(node => node.dataset.remove))
    check(`${locale}/${theme} embedded condition edits`, after.length === before - 1)
    await specimen.locator("#show-filters").click()
    await specimen.locator("#filter-dialog[open]").waitFor()
    check(`${locale}/${theme} embedded filters visible`, await specimen.locator("#filter-dialog").isVisible())
    await page.keyboard.press("Escape")
    await specimen.locator("#filter-dialog").waitFor({ state: "hidden" })
    const nextTheme = theme === "light" ? "dark" : "light"
    await page.getByRole("banner").getByRole("button", { name: common.theme[nextTheme] }).click()
    await specimen.locator(`html[data-theme="${nextTheme}"]`).waitFor({ state: "attached" })
    check(`${locale}/${theme} theme switch preserves commerce state`,
      JSON.stringify(await conditions.evaluateAll(nodes => nodes.map(node => node.dataset.remove))) === JSON.stringify(after))
    await page.getByRole("banner").getByRole("button", { name: common.theme[theme] }).click()
    const budget = page.getByLabel(copy.budget, { exact: true })
    await budget.fill("-5")
    check(`${locale}/${theme} invalid budget`, await budget.getAttribute("aria-invalid") === "true" && await page.getByRole("button", { name: copy.apply }).isDisabled())
    await budget.fill("5000")
    await page.getByRole("button", { name: copy.apply }).click()
    check(`${locale}/${theme} local confirmation`, await page.getByRole("status").filter({ hasText: copy.applied }).isVisible())
    const toggle = page.getByRole("switch", { name: copy.explain })
    const thumbContrast = await toggle.evaluate(input => {
      const track = input.nextElementSibling
      const luminance = element => {
        const channels = getComputedStyle(element).backgroundColor.match(/[\d.]+/g).slice(0, 3).map(Number).map(channel => channel / 255).map(channel => channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4)
        return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722
      }
      const values = [luminance(track), luminance(track.firstElementChild)].sort((a, b) => a - b)
      return (values[1] + 0.05) / (values[0] + 0.05)
    })
    check(`${locale}/${theme} switch thumb contrast`, thumbContrast >= 3)
    await toggle.focus()
    await page.keyboard.press("Space")
    check(`${locale}/${theme} switch keyboard`, !await toggle.isChecked())
    const trigger = page.getByRole("button", { name: copy.openDialog })
    await trigger.click()
    const dialog = page.getByRole("dialog")
    await dialog.waitFor()
    check(`${locale}/${theme} heading focus`, await dialog.getByRole("heading").evaluate(node => node === document.activeElement))
    for (let i = 0; i < 6; i++) await page.keyboard.press("Tab")
    check(`${locale}/${theme} focus containment`, await dialog.evaluate(node => node.contains(document.activeElement)))
    await page.keyboard.press("Escape")
    await dialog.waitFor({ state: "hidden" })
    check(`${locale}/${theme} return focus`, await trigger.evaluate(node => node === document.activeElement))
    await page.getByRole("button", { name: copy.openSheet }).click()
    await dialog.waitFor()
    const bounds = await dialog.boundingBox()
    check(`${locale}/${theme} sheet fits`, bounds.x >= 0 && bounds.x + bounds.width <= 376)
    await page.keyboard.press("Escape")
    await dialog.waitFor({ state: "hidden" })
    await page.goto("http://127.0.0.1:5179/")
    await page.waitForURL("**/demo")
    check(`${locale}/${theme} demo home`, await page.frameLocator("iframe").getByRole("combobox").first().isEnabled())
    await context.close()
  }
  check("no runtime errors", report.errors.length === 0)
  report.passed = true
} catch (error) {
  report.failure = error.message
  throw error
} finally {
  writeFileSync(join(out, "checks.json"), `${JSON.stringify(report, null, 2)}\n`)
  await browser.close()
  process.stdout.write(JSON.stringify({ passed: report.passed, failure: report.failure, matrix: report.matrix.length, axe: report.axe, checks: report.checks.length, errors: report.errors }))
}
