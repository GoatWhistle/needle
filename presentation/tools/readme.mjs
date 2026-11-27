import fs from "node:fs"
import path from "node:path"
import { pathToFileURL } from "node:url"
import { ROOT, REPO } from "./assemble.mjs"
import { launch } from "./browser.mjs"

const SOURCE = path.join(ROOT, "readme", "assets.html")
const DATA = path.join(ROOT, "readme", "readme.json")
const OUT = path.join(REPO, "docs", "readme")
const README = path.join(REPO, "README.md")
const THEMES = ["light", "dark"]
const ROWS = ["buttons", "status", "stack", "nav"]
const LINE = 660
const GAP = 6
const MERMAID_INIT = /^%%\{init:.*\}%%\s*$/

const data = JSON.parse(fs.readFileSync(DATA, "utf8"))
const items = {
  buttons: (data.buttons ?? []).map((b) => ({ ...b, asset: `cta-${b.name}`, alt: b.label })),
  status: (data.status ?? []).map((b, i) => ({ ...b, asset: `badge-status-${i + 1}`, alt: [b.label, b.value].filter(Boolean).join(": ") })),
  stack: (data.stack ?? []).map((b, i) => ({ ...b, asset: `badge-stack-${i + 1}`, alt: [b.label, b.value].filter(Boolean).join(": ") })),
  nav: (data.nav ?? []).map((b, i) => ({ ...b, asset: `badge-nav-${i + 1}`, alt: b.value })),
}

fs.mkdirSync(OUT, { recursive: true })

const browser = await launch()
const page = await browser.newPage({ viewport: { width: 1100, height: 1600 }, deviceScaleFactor: 2 })
await page.goto(pathToFileURL(SOURCE).href)
await page.evaluate(
  (rows) => {
    const target = document.getElementById("generated")
    const icon = (name) => document.querySelector(`#icons [data-icon="${name}"]`)?.cloneNode(true)
    const part = (cls, text) => {
      const span = document.createElement("span")
      span.className = cls
      const inner = document.createElement("span")
      inner.className = "text"
      inner.textContent = text
      span.append(inner)
      return span
    }
    for (const b of rows.buttons) {
      const el = document.createElement("span")
      el.className = `cta${b.primary ? " is-primary" : ""}`
      el.dataset.asset = b.asset
      const svg = icon(b.icon)
      if (svg) el.append(svg)
      el.append(part("button-label", b.label))
      target.append(el)
    }
    for (const kind of ["status", "stack", "nav"]) {
      for (const b of rows[kind]) {
        const el = document.createElement("span")
        el.className = ["badge", kind === "nav" ? "is-nav" : "", b.tone ? `is-${b.tone}` : ""].filter(Boolean).join(" ")
        el.dataset.asset = b.asset
        if (b.label) el.append(part("label", b.label))
        el.append(part("value", b.value))
        target.append(el)
      }
    }
  },
  items,
)
await page.evaluate(() => document.fonts.ready)
await page.evaluate(() => {
  const canvas = document.createElement("canvas").getContext("2d")
  for (const asset of document.querySelectorAll("#generated [data-asset]")) {
    const texts = [...asset.querySelectorAll(".text")]
    const shifts = texts.map((el) => {
      const style = getComputedStyle(el)
      canvas.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`
      const cap = canvas.measureText("H").actualBoundingBoxAscent
      return Math.max(...texts.map((t) => canvas.measureText(t.textContent).actualBoundingBoxAscent)) - cap
    })
    const shift = Math.min(0, ...shifts) / 2
    for (const el of texts) el.style.transform = `translateY(${shift.toFixed(2)}px)`
  }
})

const sizes = {}
for (const theme of THEMES) {
  await page.evaluate((value) => {
    document.documentElement.dataset.theme = value
  }, theme)
  await page.evaluate(() => Promise.all([
    document.fonts.ready,
    ...Array.from(document.images, (image) => image.decode()),
  ]))
  const assets = page.locator("[data-asset]")
  const count = await assets.count()
  for (let i = 0; i < count; i += 1) {
    const name = await assets.nth(i).getAttribute("data-asset")
    const asset = assets.nth(i)
    const width = await asset.evaluate((element) => Math.ceil(element.getBoundingClientRect().width))
    await asset.evaluate((element, width) => { element.style.width = `${width}px` }, width)
    await asset.screenshot({ path: path.join(OUT, `${name}.${theme}.png`), omitBackground: true })
    const box = await asset.boundingBox()
    sizes[name] = { width, height: box.height }
  }
}

await page.evaluate(() => {
  document.documentElement.dataset.theme = "light"
})
const palette = await page.evaluate(() => ({
  primaryBorderColor: getComputedStyle(document.body).getPropertyValue("--border-strong").trim(),
  fontFamily: getComputedStyle(document.body).fontFamily,
}))
await browser.close()

const escape = (text) => String(text).replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;")
const picture = (name, alt) => {
  const { width, height } = sizes[name]
  return `<picture><source media="(prefers-color-scheme: dark)" srcset="docs/readme/${name}.dark.png"><img src="docs/readme/${name}.light.png" alt="${escape(alt)}" width="${width}" height="${height}"></picture>`
}
const tag = (b) => (b.href ? `  <a href="${escape(b.href)}">${picture(b.asset, b.alt)}</a>` : `  ${picture(b.asset, b.alt)}`)
const span = (line) => line.reduce((sum, b) => sum + sizes[b.asset].width, 0) + GAP * Math.max(0, line.length - 1)
const fill = (list, limit) => {
  const lines = [[]]
  for (const b of list) {
    if (lines.at(-1).length && span([...lines.at(-1), b]) > limit) lines.push([])
    lines.at(-1).push(b)
  }
  return lines
}
const balance = (list) => {
  const count = fill(list, LINE).length
  let low = Math.max(...list.map((b) => sizes[b.asset].width))
  let high = LINE
  while (high - low > 1) {
    const mid = Math.floor((low + high) / 2)
    if (fill(list, mid).length <= count) high = mid
    else low = mid
  }
  return fill(list, high)
}
const row = (list) =>
  list.length
    ? balance(list)
        .map((line) => line.map(tag).join("\n"))
        .join("\n  <br>\n")
    : ""

let readme = fs.readFileSync(README, "utf8")
for (const kind of ROWS) {
  const block = new RegExp(`(<!-- readme:${kind} -->)[\\s\\S]*?(<!-- /readme:${kind} -->)`)
  if (!block.test(readme)) {
    throw new Error(`README.md is missing the readme:${kind} marker pair`)
  }
  readme = readme.replace(block, (match, open, close) => `${open}\n${row(items[kind])}\n  ${close}`)
}
for (const name of ["banner", "mark"]) {
  const tag = new RegExp(`<img src="docs/readme/${name}\\.light\\.png"([^>]*?)\\s*/?>`, "g")
  readme = readme.replace(tag, (match, attrs) => {
    const rest = attrs.replace(/\s(width|height)="[^"]*"/g, "")
    return `<img src="docs/readme/${name}.light.png"${rest} width="${sizes[name].width}" height="${sizes[name].height}">`
  })
}
const init = `%%{init: ${JSON.stringify({ themeVariables: palette })}}%%`
let blocks = 0
const lines = readme.split(/\r?\n/)
const output = []
for (let i = 0; i < lines.length; i += 1) {
  output.push(lines[i])
  if (lines[i].trim() !== "```mermaid") continue
  blocks += 1
  output.push(init)
  if (MERMAID_INIT.test(lines[i + 1] ?? "")) i += 1
}
fs.writeFileSync(README, output.join("\n"))

const generatedNames = new Set(Object.keys(sizes).flatMap((name) => THEMES.map((theme) => `${name}.${theme}.png`)))
for (const name of fs.readdirSync(OUT)) {
  if (/^(cta-|badge-).+\.(light|dark)\.png$/.test(name) && !generatedNames.has(name)) {
    fs.unlinkSync(path.join(OUT, name))
  }
}
const counts = ROWS.map((kind) => `${kind} ${items[kind].length}`).join(", ")
console.log(`docs/readme: banner, mark, ${counts}; light and dark at 2x`)
console.log(`README rows rebuilt from readme/readme.json; mermaid blocks themed: ${blocks}`)
