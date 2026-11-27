import fs from "node:fs"
import path from "node:path"
import { pathToFileURL } from "node:url"
import { ROOT, REPO } from "./assemble.mjs"
import { launch } from "./browser.mjs"

const markdown = fs.readFileSync(path.join(REPO, "README.md"), "utf8")
const boundary = markdown.search(/^>\s+\*\*/m)
if (boundary < 0) throw new Error("README.md is missing its main rule")
const head = markdown.slice(0, boundary)
const output = path.join(ROOT, "shots")
fs.mkdirSync(output, { recursive: true })
const base = pathToFileURL(REPO + path.sep).href
const html = `<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><base href="${base}">
<style>
body {margin:0; font:16px/1.5 -apple-system, "Segoe UI", Helvetica, Arial, sans-serif}
main {max-width:700px; margin:0 auto; padding:32px}
p {margin:0 0 16px}
img {max-width:100%; height:auto; vertical-align:middle}
sub {font-size:85%}
@media (prefers-color-scheme:dark) {body{background:#0d1117; color:#e6edf3} a{color:#4493f8}}
@media (prefers-color-scheme:light) {body{background:white; color:#1f2328} a{color:#0969da}}
</style></head><body><main>${head}</main></body></html>`

const browser = await launch()
try {
  for (const colorScheme of ["light", "dark"]) {
    const page = await browser.newPage({ viewport: { width: 764, height: 800 }, colorScheme })
    await page.goto(pathToFileURL(path.join(ROOT, "readme", "assets.html")).href)
    await page.setContent(html)
    await page.evaluate(() => Promise.all(Array.from(document.images, (image) => image.decode())))
    await page.screenshot({ path: path.join(output, `readme-${colorScheme}.png`), fullPage: true })
    await page.close()
  }
} finally {
  await browser.close()
}
console.log("Rendered the README header in shots/readme-light.png and shots/readme-dark.png")
