import { readFileSync } from "node:fs"
import { dirname, join, resolve } from "node:path"
import { fileURLToPath } from "node:url"

const base = dirname(fileURLToPath(import.meta.url))
const frontend = resolve(base, "../../../frontend")
const names = ["palette", "semantic", "radius", "space", "typography", "elevation", "motion", "keyframes"]
const font = readFileSync(join(frontend, "public/fonts/onest-variable.ttf")).toString("base64")
const source = names.map(name => readFileSync(join(frontend, `src/shared/styles/tokens/${name}.css`), "utf8")).join("\n")

export const tokens = `@font-face{font-family:Onest;src:url("data:font/ttf;base64,${font}") format("truetype");font-weight:100 900;font-display:swap}\n${source}\n${readFileSync(join(base, "tokens.css"), "utf8")}`

export function colour(name, theme = "light") {
  const values = new Map()
  for (const block of source.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    if (!block[1].includes(":root") || block[1].includes("data-theme=\"dark\"") && theme !== "dark") continue
    for (const entry of block[2].matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) values.set(entry[1], entry[2].trim())
  }
  let value = values.get(name)
  for (let depth = 0; depth < 10 && value?.startsWith("var("); depth++) value = values.get(value.slice(4, -1))
  if (!value || !value.startsWith("#")) throw new Error(`Unresolved asset colour: ${name}`)
  return value
}
