import { readFileSync } from "node:fs"

export function brandArt(part, theme) {
  const file = new URL(`../../docs/brand/mascot/${part}-${theme}.svg`, import.meta.url)
  return readFileSync(file, "utf8").replace(/<title>[^<]*<\/title>\s*/, "").trim()
}
