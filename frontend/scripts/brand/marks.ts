import { readFileSync } from "node:fs"
import { join } from "node:path"
import type { ThemeName } from "../checks/themes.ts"
import { readTokenSources, themeColor } from "../tokenSources.ts"

export interface ThemePalette {
  readonly accent: string
  readonly onAccent: string
  readonly base: string
  readonly surface: string
  readonly raised: string
  readonly muted: string
  readonly material: string
  readonly onMaterial: string
}

export type BrandPalette = Readonly<Record<ThemeName, ThemePalette>>

const PALETTE_TOKENS: Readonly<Record<keyof ThemePalette, string>> = {
  accent: "--brand-accent",
  onAccent: "--action-primary-text",
  base: "--text-primary",
  surface: "--surface-base",
  raised: "--surface-raised",
  muted: "--text-secondary",
  material: "--surface-material",
  onMaterial: "--text-on-material",
}

export function readPalette(frontendRoot: string): BrandPalette {
  const sources = readTokenSources(frontendRoot)
  const pick = (theme: ThemeName): ThemePalette => {
    const entries = Object.entries(PALETTE_TOKENS).map(([key, token]) => {
      const color = themeColor(sources, theme, token)
      if (color === null) throw new Error(`token ${token} has no ${theme} value`)
      return [key, color]
    })
    return Object.fromEntries(entries) as unknown as ThemePalette
  }
  return { light: pick("light"), dark: pick("dark") }
}

export type MascotPart = "mascot" | "micro" | "lockup" | "wordmark"

export function readArtwork(repoRoot: string, part: MascotPart, theme: ThemeName): string {
  return readFileSync(join(repoRoot, "docs/brand/mascot", `${part}-${theme}.svg`), "utf8")
}

export function faviconSvg(light: string, dark: string): string {
  const inner = (svg: string) =>
    svg
      .slice(svg.indexOf(">") + 1, svg.lastIndexOf("</svg>"))
      .replace(/<title>[\s\S]*?<\/title>/, "")
      .trim()
  const box = /viewBox="([^"]+)"/.exec(light)?.[1]
  if (!box || !dark.includes(`viewBox="${box}"`)) throw new Error("Favicon viewBoxes must match")
  const css =
    ".night{display:none}@media (prefers-color-scheme:dark){.day{display:none}.night{display:inline}}"
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}"><title>Needle</title><style>${css}</style><g class="day">${inner(light)}</g><g class="night">${inner(dark)}</g></svg>\n`
}
