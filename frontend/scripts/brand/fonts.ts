import { copyFileSync, mkdirSync, readFileSync } from "node:fs"
import { dirname, join } from "node:path"

export function localFontCss(frontendRoot: string, target?: string): string {
  const name = "onest-variable.ttf"
  const source = join(frontendRoot, "public", "fonts", name)
  const buffer = readFileSync(source)
  let url = `data:font/ttf;base64,${buffer.toString("base64")}`
  if (target) {
    const folder = join(dirname(target), "fonts")
    mkdirSync(folder, { recursive: true })
    copyFileSync(source, join(folder, name))
    url = `fonts/${name}`
  }
  return `@font-face{font-family:Onest;font-style:normal;font-weight:100 900;font-display:swap;src:url("${url}") format("truetype")}`
}
