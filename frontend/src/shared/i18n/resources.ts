import type { Locale } from "./locale"
import enCommon from "./locales/en/common.json"
import enDesign from "./locales/en/design.json"
import enErrors from "./locales/en/errors.json"
import enHealth from "./locales/en/health.json"
import enHome from "./locales/en/home.json"
import enResponsive from "./locales/en/responsive.json"
import enSearch from "./locales/en/search.json"
import enStaff from "./locales/en/staff.json"
import ruCommon from "./locales/ru/common.json"
import ruDesign from "./locales/ru/design.json"
import ruErrors from "./locales/ru/errors.json"
import ruHealth from "./locales/ru/health.json"
import ruHome from "./locales/ru/home.json"
import ruResponsive from "./locales/ru/responsive.json"
import ruSearch from "./locales/ru/search.json"
import ruStaff from "./locales/ru/staff.json"

export const NAMESPACES = [
  "common",
  "errors",
  "design",
  "health",
  "home",
  "responsive",
  "search",
  "staff",
] as const

export type Namespace = (typeof NAMESPACES)[number]

export const DEFAULT_NAMESPACE: Namespace = "common"

const en = {
  common: enCommon,
  errors: enErrors,
  design: enDesign,
  health: enHealth,
  home: enHome,
  responsive: enResponsive,
  search: enSearch,
  staff: enStaff,
}

const ru = {
  common: ruCommon,
  errors: ruErrors,
  design: ruDesign,
  health: ruHealth,
  home: ruHome,
  responsive: ruResponsive,
  search: ruSearch,
  staff: ruStaff,
}

export type Dictionary = typeof en

export const resources = { en, ru } satisfies Record<Locale, Record<Namespace, object>>
