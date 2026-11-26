import { resolve } from "node:path"
import postcss, { type AnyNode } from "postcss"
import type { Plugin } from "vite"
import { readTokenSources } from "./tokenSources.ts"

const INDEX = "virtual:needle-token-groups"
const FILES = { css: "design/tokens.css", json: "design/tokens.json" } as const

const formats = new Map(
  Object.entries(FILES).map(([format, file]) => [`/${file}`, format as keyof typeof FILES]),
)

function tokenFiles(root: string) {
  const sources = readTokenSources(root)
  const groups: Record<string, string[]> = {}
  const rules = sources.flatMap(({ name, text }) => {
    const group = name.replace(".css", "")
    const entries: { selector: string; media: string[]; values: Record<string, string> }[] = []
    const names = new Set<string>()
    postcss
      .parse(text, { from: resolve(root, "src/shared/styles/tokens", name) })
      .walkRules((rule) => {
        const values: Record<string, string> = {}
        rule.each((node) => {
          if (node.type === "decl" && node.prop.startsWith("--")) {
            values[node.prop] = node.value
            names.add(node.prop)
          }
        })
        if (!Object.keys(values).length) return
        const media: string[] = []
        for (let parent: AnyNode | undefined = rule.parent; parent; parent = parent.parent) {
          if (parent.type === "atrule" && parent.name === "media") media.unshift(parent.params)
        }
        entries.push({ selector: rule.selector, media, values })
      })
    if (names.size) groups[group] = [...names]
    return entries.map((entry) => ({ group, ...entry }))
  })
  return {
    groups,
    css: sources.map(({ text }) => text).join("\n"),
    json: JSON.stringify(rules, null, 2),
  }
}

export function designTokens(root: string): Plugin {
  const directory = resolve(root, "src/shared/styles/tokens").replaceAll("\\", "/")
  const id = `\0${INDEX}`
  return {
    name: "needle-design-tokens",
    resolveId(source) {
      return source === INDEX ? id : undefined
    },
    load(source) {
      if (source !== id) return
      for (const file of readTokenSources(root)) this.addWatchFile(resolve(directory, file.name))
      return `export const groups = ${JSON.stringify(tokenFiles(root).groups)}`
    },
    handleHotUpdate({ file, server, modules }) {
      if (!file.replaceAll("\\", "/").startsWith(`${directory}/`)) return
      const index = server.moduleGraph.getModuleById(id)
      return index ? [...modules, index] : undefined
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const route = req.url?.split("?")[0]
        const format = formats.get(route ?? "")
        if (!format) return next()
        res.setHeader(
          "Content-Type",
          format === "css" ? "text/css; charset=utf-8" : "application/json; charset=utf-8",
        )
        res.end(req.method === "HEAD" ? undefined : tokenFiles(root)[format])
      })
    },
    generateBundle() {
      const assets = tokenFiles(root)
      for (const format of ["css", "json"] as const)
        this.emitFile({ type: "asset", fileName: FILES[format], source: assets[format] })
    },
  }
}
