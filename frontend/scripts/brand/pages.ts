import type { RasterAsset } from "./assets.ts"
import type { ThemePalette } from "./marks.ts"

const page = (body: string): string =>
  `<!doctype html><html><head><meta charset="utf-8"><style>*{box-sizing:border-box;margin:0;padding:0}body{background:transparent}svg{display:block;width:100%;height:100%}</style></head><body>${body}</body></html>`

export function tileHtml(mark: string, size: number): string {
  return page(`<div id="asset" style="width:${size}px;height:${size}px">${mark}</div>`)
}

export function rasterHtml(mark: string, asset: RasterAsset, colors: ThemePalette): string {
  const fill = asset.kind === "maskable" ? 0.5 : 0.62
  return page(
    `<div id="asset" style="width:${asset.size}px;height:${asset.size}px;display:grid;place-items:center;background:${colors.surface}"><div style="width:${Math.round(asset.size * fill)}px;height:${Math.round(asset.size * fill)}px">${mark}</div></div>`,
  )
}
