import type { ThemePalette } from "./marks.ts"

export const SOCIAL_FORMATS = [
  { name: "og", width: 1200, height: 630 },
  { name: "square", width: 1200, height: 1200 },
  { name: "story", width: 1080, height: 1920 },
] as const

export interface SocialText {
  readonly tagline: string
  readonly site: string
  readonly query: string
  readonly note: string
}

interface SocialArt {
  readonly mascot: string
  readonly wordmark: string
}

const escapeHtml = (text: string): string =>
  text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")

export function socialHtml(
  text: SocialText,
  colors: ThemePalette,
  fonts: string,
  family: string,
  format: (typeof SOCIAL_FORMATS)[number],
  locale: string,
  art: SocialArt,
): string {
  return `<!doctype html><html lang="${locale}"><head><meta charset="utf-8"><style>${fonts}
  *{box-sizing:border-box;margin:0}
  #asset{width:${format.width}px;height:${format.height}px;overflow:hidden;display:grid;grid-template-rows:auto minmax(0,1fr) auto;background:${colors.surface};color:${colors.base};font-family:${family};-webkit-font-smoothing:antialiased}
  header{margin:48px 58px 0;display:flex;align-items:center;justify-content:space-between}
  .signature{width:188px}.signature svg,.character svg{width:100%;height:auto;display:block}
  header span{font-size:23px;color:${colors.muted}}
  article{display:flex;align-items:center;justify-content:space-between;padding:0 60px;gap:32px}
  h1{max-width:55%;font-size:85px;line-height:.99;letter-spacing:-.058em;font-weight:520;text-wrap:balance}
  .scene{position:relative;flex:1;align-self:stretch;display:flex;align-items:center;justify-content:center}
  .character{width:86%}
  footer{display:flex;align-items:center;justify-content:space-between;background:${colors.accent};color:${colors.onAccent};min-height:144px}
  .search-mark{width:49px;height:49px;flex:none;margin-right:63px;stroke:currentColor;stroke-width:1.45;fill:none}
  .query{flex:1;min-width:0;display:grid;align-content:center;gap:7px;padding:20px 58px}
  .query span{font-size:22px}.query strong{font-weight:530;font-size:38px;line-height:1.12;letter-spacing:-.04em}
  .square header{margin:65px 70px 0}.square .signature{width:218px}
  .square article,.story article{display:grid;grid-template-rows:auto 1fr;justify-content:stretch;gap:0}
  .square article{padding:60px 70px 0}.square h1{max-width:93%;font-size:112px}
  .square .scene,.story .scene{width:70%;justify-self:end;min-height:0}
  .square .character,.story .character{width:76%}
  .square .query{padding:36px 70px}.square .query strong{font-size:42px}
  .square .search-mark,.story .search-mark{margin-right:74px}
  .story header{margin:203px 70px 0}.story .signature{width:235px}.story header span{font-size:32px}
  .story article{padding:90px 70px 35px}.story h1{font-size:132px;max-width:98%}
  .story .scene{width:94%}
  .story footer{min-height:415px;padding-bottom:124px}
  .story .query{padding:32px 35px 32px 70px;gap:20px}.story .query span{font-size:31px}.story .query strong{font-size:50px}
  </style></head><body><main id="asset" class="${format.name}">
  <header><div class="signature">${art.wordmark}</div>${text.site ? `<span>${escapeHtml(text.site)}</span>` : ""}</header>
  <article><h1>${escapeHtml(text.tagline)}</h1><figure class="scene"><div class="character">${art.mascot}</div></figure></article>
  <footer><div class="query"><span>${escapeHtml(text.note)}</span><strong>${escapeHtml(text.query)}</strong></div><svg class="search-mark" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="6.6"/><path d="m15.2 15.2 5.6 5.6" stroke-linecap="round"/></svg></footer>
  </main></body></html>`
}

export function collectionCover(
  title: readonly string[],
  art: SocialArt,
  fonts: string,
  colors: ThemePalette,
): string {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${fonts}*{box-sizing:border-box;margin:0}
  #asset{position:relative;width:1200px;height:630px;background:${colors.material};color:${colors.onMaterial};font-family:Onest,sans-serif}
  .name{position:absolute;left:52px;top:47px;width:180px}
  .mascot{position:absolute;right:150px;top:88px;width:425px}
  svg{width:100%;height:auto;display:block}
  h1{position:absolute;left:50px;bottom:56px;font-size:124px;line-height:.91;font-weight:550;letter-spacing:-.045em}
  </style></head><body><main id="asset"><div class="name">${art.wordmark}</div><h1>${title.map(escapeHtml).join("<br>")}</h1><div class="mascot">${art.mascot}</div></main></body></html>`
}
