import { mkdirSync } from "node:fs"
import path from "node:path"
import { pathToFileURL } from "node:url"
import { ROOT, REPO } from "./assemble.mjs"
import { launch } from "./browser.mjs"

const output = path.join(REPO, "docs", "brand", "readme")
mkdirSync(output, { recursive: true })
const browser = await launch()
try {
  const page = await browser.newPage({ viewport: { width: 880, height: 200 }, deviceScaleFactor: 2 })
  await page.goto(pathToFileURL(path.join(ROOT, "readme", "assets.html")).href)
  for (const theme of ["light", "dark"]) {
    await page.evaluate((theme) => { document.documentElement.dataset.theme = theme }, theme)
    await page.locator(".banner img:visible").evaluate((image) => image.decode())
    await page.locator(".banner").screenshot({ path: path.join(output, `banner.${theme}.png`), omitBackground: true })
  }
} finally {
  await browser.close()
}
