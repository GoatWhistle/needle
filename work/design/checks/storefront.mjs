import assert from "node:assert/strict"
import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { createRequire } from "node:module"
import { fileURLToPath } from "node:url"

const root = new URL("../../../", import.meta.url)
const require = createRequire(new URL("frontend/package.json", root))
const { chromium, expect } = require("@playwright/test")
const Axe = require("@axe-core/playwright").default
const base = "http://127.0.0.1:5179"
const out = new URL("work/design/review/storefront/", root)
mkdirSync(out, {recursive:true})
const copy = lang => JSON.parse(readFileSync(new URL(`work/design/software/${lang}.json`, root), "utf8"))
const browser = await chromium.launch()
const checks = []
const errors = []
const check = (label, value) => { assert.ok(value, label); checks.push(label) }
try {
  for (const locale of ["ru","en"]) for (const theme of ["light","dark"]) {
    const context = await browser.newContext({locale,colorScheme:theme,reducedMotion:"reduce"})
    const p = await context.newPage()
    p.on("pageerror",err=>errors.push(err.message))
    const words = copy(locale)
    await p.goto(base + "/demo")
    const f = p.frameLocator('iframe[data-mode="storefront"]')
    await f.getByRole("heading",{name:words.title,exact:true}).waitFor()
    const doc = f.locator("html")
    check("shop language and theme", await doc.getAttribute("lang") === locale && await doc.getAttribute("data-theme") === theme)
    check("separate shopping and design modes", await f.locator("#catalogue").count() === 1 && await f.locator("#color,#motion").count() === 0)
    for (const width of [375,768,1440]) {
      await p.setViewportSize({width,height:width===375?812:900})
      await f.locator("img").evaluateAll(images=>Promise.all(images.map(img=>img.decode())))
      check("width and single scroll viewport", await doc.evaluate(e=>e.scrollWidth <= innerWidth) && await p.evaluate(()=>document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight + 1))
      const bounds = await f.locator(".price").first().boundingBox()
      check("first price above fold", bounds.y + bounds.height < await p.evaluate(()=>innerHeight))
      if (width !== 768) await p.screenshot({path:fileURLToPath(new URL(`${locale}-${theme}-${width}.png`,out))})
    }
    const results = await new Axe({page:p}).analyze()
    if (results.violations.length) throw Error(JSON.stringify(results.violations.map(x=>({id:x.id,targets:x.nodes.map(n=>n.target)}))))
    check("axe storefront", results.violations.length === 0)
    const initial = f.locator("#exact-results .product-card").first()
    const id = await initial.getAttribute("data-id")
    const saveButton = initial.locator("[data-save]")
    await saveButton.click()
    await f.locator("#saved").click()
    check("saved selection narrows results", await f.locator(".product-card").count() === 1)
    await p.reload()
    await expect(f.locator(`[data-save="${id}"]`)).toHaveAttribute("aria-pressed","true")
    check("saved licence survives reload", true)
    const opener = f.locator(`[data-id="${id}"] h3 button`)
    await opener.click()
    const dialog = f.locator("#product-details")
    await dialog.waitFor()
    const link = await dialog.locator("a[data-partner-link]").getAttribute("href")
    const cards = JSON.parse(readFileSync(new URL("work/design/software/data.json",root),"utf8"))
    check("partner action opens the correct licence",link === cards.find(p=>p.id === id).url)
    const sheetResults = await new Axe({page:p}).analyze()
    if(sheetResults.violations.length) throw Error(JSON.stringify(sheetResults.violations.map(x=>[x.id,x.nodes.map(n=>n.target)])))
    check("licence detail accessibility",sheetResults.violations.length===0)
    await p.keyboard.press("Escape")
    await expect(opener).toBeFocused()
    await p.setViewportSize({width:375,height:812})
    const filters = f.locator("#show-filters")
    await filters.click()
    await f.locator("#filter-dialog[open]").waitFor()
    const filterResults = await new Axe({page:p}).analyze()
    if(filterResults.violations.length) throw Error(JSON.stringify(filterResults.violations.map(x=>[x.id,x.nodes.map(n=>n.target)])))
    check("mobile filter accessibility", filterResults.violations.length===0)
    await p.keyboard.press("Escape")
    await expect(filters).toBeFocused()
    await context.close()
  }
  const p=await browser.newPage()
  await p.goto(base+"/")
  await p.waitForURL("**/demo")
  await p.frameLocator("iframe").locator(".product-card").first().waitFor()
  check("storefront is the default demo entry",await p.frameLocator("iframe").locator(".product-card").first().isVisible())
  await p.getByRole("banner").locator('a[href="/design-system"]').click()
  await p.locator('a[href="/demo"]').first().click()
  await p.frameLocator("iframe").locator(".product-card").first().waitFor()
  check("round trip through the design system",new URL(p.url()).pathname==="/demo")
  check("runtime", errors.length===0)
  process.stdout.write(`${checks.length} storefront checks passed\n`)
} finally {
  writeFileSync(new URL("checks.json",out),JSON.stringify({checks,errors},null,2))
  await browser.close()
}
