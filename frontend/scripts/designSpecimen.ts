import { execFile } from "node:child_process"
import { existsSync, readdirSync, readFileSync } from "node:fs"
import { resolve } from "node:path"
import type { Plugin } from "vite"

function renderSpecimen(script: string, root: string): Promise<string> {
  return new Promise((done, reject) => {
    execFile(
      process.execPath,
      [script],
      { cwd: root, maxBuffer: 8 * 1024 * 1024 },
      (error, html) => {
        if (error) reject(error)
        else done(html)
      },
    )
  })
}

export function designSpecimen(frontendRoot: string): Plugin {
  const root = resolve(frontendRoot, "..")
  const designDirectory = resolve(root, "work/design")
  const software = resolve(designDirectory, "software")
  const images = resolve(software, "images")
  const script = resolve(software, "stdout.mjs")
  return {
    name: "needle-design-specimen",
    apply: (config, environment) => environment.command === "serve" || config.mode === "demo",
    async generateBundle() {
      this.emitFile({
        type: "asset",
        fileName: "__design/storefront.html",
        source: await renderSpecimen(script, root),
      })
      for (const file of readdirSync(images)) {
        this.emitFile({
          type: "asset",
          fileName: `design/software/${file}`,
          source: readFileSync(resolve(images, file)),
        })
      }
    },
    configureServer(server) {
      const cache = new Map<string, Promise<string>>()
      if (existsSync(script)) {
        server.watcher.add([software, resolve(designDirectory, "system")])
      }
      server.watcher.on("change", (path) => {
        const normalized = path.replaceAll("\\", "/")
        if (
          normalized.includes("/work/design/software/") ||
          normalized.includes("/work/design/system/") ||
          normalized.includes("/styles/tokens/") ||
          normalized.endsWith("/shared/styles/scrollbars.css") ||
          normalized.endsWith("/shared/styles/saved-motion.css") ||
          normalized.includes("/shared/ui/forms/select/")
        ) {
          cache.clear()
          server.ws.send({ type: "full-reload" })
        }
      })
      server.middlewares.use("/design/software", (request, response, next) => {
        const path = request.url?.split("?", 1)[0] ?? ""
        if (!/^\/[a-z0-9-]+\.webp$/.test(path)) return next()
        if (request.method !== "GET" && request.method !== "HEAD") return next()
        const file = resolve(images, path.slice(1))
        if (!existsSync(file)) return next()
        response.setHeader("Content-Type", "image/webp")
        response.end(request.method === "HEAD" ? undefined : readFileSync(file))
      })
      server.middlewares.use((request, response, next) => {
        const path = request.url?.split("?", 1)[0] ?? ""
        if (path !== "/__design/commerce" && path !== "/__design/storefront") return next()
        if (request.method !== "GET" && request.method !== "HEAD") {
          response.statusCode = 405
          response.setHeader("Allow", "GET, HEAD")
          response.end()
          return
        }
        if (!existsSync(script)) {
          response.statusCode = 404
          response.end()
          return
        }
        const pending = cache.get(path) ?? renderSpecimen(script, root)
        cache.set(path, pending)
        pending
          .then((html) => {
            response.setHeader("Content-Type", "text/html; charset=utf-8")
            response.setHeader("Cache-Control", "no-store")
            response.setHeader("Content-Security-Policy", "frame-ancestors 'self'")
            response.end(request.method === "HEAD" ? undefined : html)
          })
          .catch(() => {
            if (cache.get(path) === pending) cache.delete(path)
            response.statusCode = 500
            response.end("Design specimen could not be generated")
          })
      })
    },
  }
}
