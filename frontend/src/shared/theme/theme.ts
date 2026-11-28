export const THEMES = ["light", "dark"] as const

export type Theme = (typeof THEMES)[number]

export const THEME_STORAGE_KEY = "app-theme"

export const DEFAULT_THEME: Theme = "light"

export function isTheme(value: unknown): value is Theme {
  return typeof value === "string" && (THEMES as readonly string[]).includes(value)
}

export function readStoredTheme(): Theme | null {
  try {
    const stored = globalThis.localStorage?.getItem(THEME_STORAGE_KEY)
    return isTheme(stored) ? stored : null
  } catch {
    return null
  }
}

export function storeTheme(theme: Theme): void {
  try {
    globalThis.localStorage?.setItem(THEME_STORAGE_KEY, theme)
  } catch {
    return
  }
}

export function applyTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme
}
