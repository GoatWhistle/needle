import type { Locale } from "./locale"
import enCommon from "./locales/en/common.json"
import enErrors from "./locales/en/errors.json"
import enHealth from "./locales/en/health.json"
import enSearch from "./locales/en/search.json"
import enStaff from "./locales/en/staff.json"
import ruCommon from "./locales/ru/common.json"
import ruErrors from "./locales/ru/errors.json"
import ruHealth from "./locales/ru/health.json"
import ruSearch from "./locales/ru/search.json"
import ruStaff from "./locales/ru/staff.json"

export const NAMESPACES = ["common", "errors", "health", "search", "staff"] as const

export type Namespace = (typeof NAMESPACES)[number]

export const DEFAULT_NAMESPACE: Namespace = "common"

const en = {
  common: enCommon,
  errors: enErrors,
  health: enHealth,
  search: enSearch,
  staff: enStaff,
}

const ru = {
  common: ruCommon,
  errors: ruErrors,
  health: ruHealth,
  search: ruSearch,
  staff: ruStaff,
}

export type Dictionary = typeof en

export const resources = { en, ru } satisfies Record<Locale, Record<Namespace, object>>
