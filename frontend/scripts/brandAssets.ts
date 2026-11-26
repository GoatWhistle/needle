import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { dirname, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"
import { chromium, type Page } from "@playwright/test"
import { ICO_SIZES, type Locale, MANIFEST, META_LOCALE, ogFile, RASTERS } from "./brand/assets.ts"
import { buildIco, type PngImage } from "./brand/binary.ts"
import { localFontCss } from "./brand/fonts.ts"
import { faviconSvg, readArtwork, readPalette } from "./brand/marks.ts"
import { rasterHtml, tileHtml } from "./brand/pages.ts"
import { collectionCover, SOCIAL_FORMATS, socialHtml } from "./brand/social.ts"

interface CommonWords {
  readonly app: { readonly name: string; readonly tagline: string }
  readonly meta: { readonly description: string }
}

const frontendRoot = resolve(fileURLToPath(new URL("..", import.meta.url)))
const repoRoot = resolve(frontendRoot, "..")
const publicDir = join(frontendRoot, "public")
const LOCALES: readonly Locale[] = ["ru", "en"]

function words(locale: Locale): CommonWords {
  const file = join(frontendRoot, "src", "shared", "i18n", "locales", locale, "common.json")
  return JSON.parse(readFileSync(file, "utf8")) as CommonWords
}

function fontFamily(): string {
  const css = readFileSync(
    join(frontendRoot, "src", "shared", "styles", "tokens", "typography.css"),
    "utf8",
  )
  return /--font-sans:\s*([^;]+);/.exec(css)?.[1]?.replace(/\s+/g, " ").trim() ?? "sans-serif"
}

function write(file: string, data: string | Buffer): void {
  const target = join(publicDir, file)
  mkdirSync(dirname(target), { recursive: true })
  writeFileSync(target, data)
}

async function shoot(page: Page, html: string): Promise<Buffer> {
  await page.setContent(html)
  await page.evaluate(() => document.fonts.ready)
  return page.locator("#asset").screenshot({ omitBackground: true })
}

const palette = readPalette(frontendRoot)
const artwork = (theme: "light" | "dark") => ({
  mascot: readArtwork(repoRoot, "mascot", theme),
  wordmark: readArtwork(repoRoot, "wordmark", theme),
  lockup: readArtwork(repoRoot, "lockup", theme),
  micro: readArtwork(repoRoot, "micro", theme),
})
const themedArt = { light: artwork("light"), dark: artwork("dark") }
for (const theme of ["light", "dark"] as const) {
  for (const [part, svg] of Object.entries(themedArt[theme]))
    write(`brand/${part}-${theme}.svg`, svg)
}
write("brand/sticker.svg", readFileSync(join(repoRoot, "docs/brand/mascot/sticker.svg")))
const site = process.env.SITE_URL?.replace(/^https?:\/\//, "").replace(/\/$/, "") ?? ""

const tab = faviconSvg(themedArt.light.micro, themedArt.dark.micro)
write("favicon.svg", tab)

const browser = await chromium.launch()
const page = await browser.newPage({ deviceScaleFactor: 1 })
const ico: PngImage[] = []
for (const size of ICO_SIZES)
  ico.push({
    size,
    data: await shoot(page, tileHtml(tab, size)),
  })
write("favicon.ico", buildIco(ico))
for (const asset of RASTERS)
  write(asset.file, await shoot(page, rasterHtml(themedArt.light.mascot, asset, palette.light)))
const fonts = localFontCss(frontendRoot)
const family = fontFamily()
const mediaCopy = JSON.parse(
  readFileSync(join(repoRoot, "docs", "brand", "social-copy.json"), "utf8"),
) as Record<
  Locale,
  { readonly query: string; readonly note: string; readonly collection: readonly string[] }
>
for (const locale of LOCALES) {
  const text = words(locale)
  const cover = collectionCover(mediaCopy[locale].collection, themedArt.light, fonts, palette.light)
  writeFileSync(join(repoRoot, `docs/brand/mascot/cover-${locale}.png`), await shoot(page, cover))
  const card = {
    tagline: text.app.tagline,
    site,
    ...mediaCopy[locale],
  }
  for (const theme of ["light", "dark"] as const) {
    for (const format of SOCIAL_FORMATS) {
      const png = await shoot(
        page,
        socialHtml(card, palette[theme], fonts, family, format, locale, themedArt[theme]),
      )
      write(`social/${format.name}-${locale}-${theme}.png`, png)
      if (theme === "light" && format.name === "og") write(ogFile(locale), png)
    }
  }
}
await browser.close()

const meta = words(META_LOCALE)
const manifest = {
  name: meta.app.name,
  short_name: meta.app.name,
  description: meta.meta.description,
  lang: META_LOCALE,
  start_url: "/",
  scope: "/",
  display: "standalone",
  background_color: palette.light.surface,
  theme_color: palette.light.surface,
  icons: RASTERS.filter((asset) => asset.file.startsWith("icons/")).map((asset) => ({
    src: `/${asset.file}`,
    sizes: `${asset.size}x${asset.size}`,
    type: "image/png",
    purpose: asset.kind === "maskable" ? "maskable" : "any",
  })),
}
write(MANIFEST, `${JSON.stringify(manifest, null, 2)}\n`)

process.stdout.write(
  `public/: favicon.svg (light and dark), favicon.ico ${ICO_SIZES.join("/")}, ${RASTERS.map((asset) => asset.file).join(", ")}, ${LOCALES.map(ogFile).join(", ")}, ${MANIFEST}\n`,
)
