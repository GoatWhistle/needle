import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { createRequire } from "node:module"

const root = new URL("../../../", import.meta.url)
const require = createRequire(new URL("frontend/package.json", root))
const { chromium, expect } = require("@playwright/test")
const Axe = require("@axe-core/playwright").default
const base = process.env.NEEDLE_PREVIEW || "http://127.0.0.1:5179"
const products = JSON.parse(readFileSync(new URL("work/design/software/data.json", root), "utf8"))
const nameOf = (id, locale) => products.find(product => product.id === id).name[locale]
const picker = (scope, source) => scope.locator(`needle-select:has(${source}) button[role="combobox"]`)

async function checkBounds(list, trigger, width) {
  const fits = await list.evaluate(element => {
    const rect = element.getBoundingClientRect()
    const middle = document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2)
    return rect.left >= -1 && rect.top >= -1 && rect.right <= innerWidth + 1 &&
      rect.bottom <= innerHeight + 1 && element.scrollWidth <= element.clientWidth + 1 &&
      element.contains(middle)
  })
  assert.ok(fits, `Open options must fit and receive input at ${width}px`)
  const listBox = await list.boundingBox()
  const control = await trigger.boundingBox()
  assert.ok(listBox.width >= Math.min(control.width, width - 32) - 1, "Menu narrower than its field")
  if (width <= 375) {
    const rows = await list.getByRole("option").evaluateAll(items => items.map(item => item.getBoundingClientRect().height))
    assert.ok(rows.every(size => size >= 43.9), `Touch targets under 44px at ${width}px: ${rows}`)
  }
}

async function checkProof(page, store, locale, width) {
  const opener = store.locator('.product-card [data-proof-open="myoffice-standard"]')
  const dialog = store.locator("#proof-dialog")
  const source = dialog.locator("#proof-peer")
  const trigger = picker(dialog, "#proof-peer")
  const list = store.getByRole("listbox")
  await opener.click()
  if (width <= 375) await trigger.tap()
  else await trigger.click()
  await expect(trigger).toHaveAttribute("aria-expanded", "true")
  await expect(list.getByRole("option", { selected: true })).toHaveAccessibleName(nameOf("r7-business", locale))
  await checkBounds(list, trigger, width)
  const audit = await new Axe({ page }).analyze()
  assert.deepEqual(audit.violations.map(item => [item.id, item.nodes.map(node => node.target)]), [])
  await page.keyboard.press("End")
  await page.keyboard.press("Escape")
  await expect(list).toBeHidden()
  await expect(dialog).toBeVisible()
  await expect(trigger).toBeFocused()
  await expect(source).toHaveValue("r7-business")
  await trigger.press("Enter")
  await page.keyboard.press("Home")
  await page.keyboard.press("ArrowDown")
  await page.keyboard.press("ArrowDown")
  await page.keyboard.press("Enter")
  await expect(source).toHaveValue("alteroffice")
  await expect(trigger).toBeFocused()
  await trigger.click()
  const longName = nameOf("kaspersky-small-office", locale)
  const longOption = list.getByRole("option", { name: longName, exact: true })
  const completeLabel = await longOption.evaluate((row, name) => {
    const text = document.createTreeWalker(row, NodeFilter.SHOW_TEXT)
    while (text.nextNode()) {
      if (text.currentNode.textContent.trim() !== name) continue
      const range = document.createRange()
      range.selectNodeContents(text.currentNode)
      const bounds = row.getBoundingClientRect()
      return [...range.getClientRects()].every(rect => rect.left >= bounds.left - 1 && rect.right <= bounds.right + 1)
    }
    return false
  }, longName)
  assert.ok(completeLabel, `Long licence name clipped at ${width}px`)
  if (width <= 375) await longOption.tap()
  else await longOption.click()
  await expect(source).toHaveValue("kaspersky-small-office")
  await expect(dialog.locator(".proof-product strong").last()).toHaveText(longName)
  await expect(trigger).toBeFocused()
  await trigger.click()
  await checkBounds(list, trigger, width)
  await expect(list.getByRole("option", { selected: true })).toHaveAccessibleName(longName)
  await page.keyboard.press("d")
  await page.keyboard.press("Enter")
  assert.match(await source.inputValue(), /^drweb-/)
  await trigger.click()
  await dialog.locator("#proof-title").click()
  await expect(list).toBeHidden()
  await expect(dialog).toBeVisible()
  await page.keyboard.press("Escape")
  await expect(dialog).toBeHidden()
  await expect(opener).toBeFocused()
}

async function checkSort(store) {
  const source = store.locator("#sort")
  const trigger = picker(store, "#sort")
  const price = await source.locator('option[value="price"]').textContent()
  await expect(source).toBeHidden()
  await store.locator(".sort").click({position:{x:16, y:22}})
  const menu = store.getByRole("listbox")
  await expect(menu.getByRole("option")).toHaveCount(3)
  const buttonBox = await trigger.boundingBox()
  const menuBox = await menu.boundingBox()
  assert.ok(Math.abs(buttonBox.x+buttonBox.width-menuBox.x-menuBox.width)<2, "Sort menu should align to the end of its trigger")
  await trigger.press("Escape")
  await trigger.press("Space")
  assert.ok(await trigger.evaluate(el => el.matches(":focus-visible") && parseFloat(getComputedStyle(el).borderRadius)>0 && getComputedStyle(el).boxShadow!=="none"))
  await menu.getByRole("option", { name: price, exact: true }).click()
  await expect(source).toHaveValue("price")
  await expect(trigger).toBeFocused()
}

async function checkFacet(store) {
  const source = store.locator("#inspection-facet")
  const trigger = picker(store, "#inspection-facet")
  if (!await trigger.isVisible()) await store.locator("#inspection-toggle").click()
  const second = await source.locator("option").nth(1).evaluate(option => ({name:option.text, value:option.value}))
  await trigger.click()
  await store.getByRole("listbox").getByRole("option", {name:second.name, exact:true}).click()
  await expect(source).toHaveValue(second.value)
  await expect(trigger).toBeFocused()
}

async function checkPlatform(store) {
  const mobile = await store.locator("#show-filters").isVisible()
  if (mobile) await store.locator("#show-filters").click()
  const form = store.locator(mobile ? "#mobile-filters" : "#filter-form")
  const source = form.locator('select[data-key="platform"]')
  const trigger = picker(form, 'select[data-key="platform"]')
  await trigger.click()
  await store.getByRole("listbox").getByRole("option", {name:"Windows", exact:true}).click()
  await expect(source).toHaveValue("Windows")
  await expect(trigger).toBeFocused()
  if (mobile) await form.locator('button[type="submit"]').click()
  await expect(store.locator('[data-remove="platform"]')).toContainText("Windows")
}

const browser = await chromium.launch()
const errors = []
try {
  for (const colorScheme of ["light", "dark"]) {
    for (const width of [320, 375, 1440]) {
      const locale = (width === 375) === (colorScheme === "light") ? "ru" : "en"
      const context = await browser.newContext({ locale, colorScheme, reducedMotion:"reduce", viewport:{width, height:800}, hasTouch:width <= 375 })
      if (colorScheme === "light" && width !== 375 || colorScheme === "dark" && width === 375) {
        await context.addInitScript(() => {
          delete HTMLElement.prototype.showPopover
          delete HTMLElement.prototype.hidePopover
        })
      }
      try {
        const page = await context.newPage()
        page.on("pageerror", error => errors.push(error.message))
        await page.goto(base + "/demo")
        const store = page.frameLocator('iframe[data-mode="storefront"]')
        await checkProof(page, store, locale, width)
        await checkSort(store)
        await checkFacet(store)
        await checkPlatform(store)
        await page.goto(base + "/design-system#forms")
        const field = page.locator("#forms needle-select")
        const guideTrigger = field.getByRole("combobox")
        await guideTrigger.click()
        await field.getByRole("option", {name:"Linux", exact:true}).click()
        await expect(guideTrigger).toHaveText("Linux")
      } finally {
        await context.close()
      }
    }
  }
  assert.deepEqual(errors, [])
  console.log("Comparison, sort, condition and platform menus passed at 320, 375 and 1440px in light and dark themes.")
} finally {
  await browser.close()
}
