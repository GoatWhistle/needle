import { useLocation, useSearchParams } from "react-router"
import { useTranslation } from "@/shared/i18n"
import { LinkTabs } from "@/shared/ui"
import { ProfilePicker } from "./profile-picker"
import styles from "./result-tabs.module.css"
import { searchKeyOf } from "./search-key"

export const resultViews = ["products", "compare", "trace"] as const
export type ResultView = (typeof resultViews)[number]

const labels = {
  products: "search:views.products",
  compare: "search:views.compare",
  trace: "search:views.trace",
} as const

export function resultView(params: URLSearchParams): ResultView {
  const requested = params.get("tab") ?? (params.get("compare") ? "compare" : "products")
  return resultViews.find((view) => view === requested) ?? "products"
}

export function ResultTabs() {
  const { t } = useTranslation()
  const location = useLocation()
  const [params] = useSearchParams()
  const current = resultView(params)
  const searchKey = searchKeyOf(location)
  function to(view: ResultView) {
    const next = new URLSearchParams(params)
    const legacy = next.get("compare")
    if (legacy && !next.get("q")) next.set("q", legacy)
    next.delete("compare")
    if (view === "products") next.delete("tab")
    else next.set("tab", view)
    return `/search?${next}`
  }
  return (
    <div className={styles.bar}>
      <LinkTabs
        replace
        label={t("search:views.label")}
        tabs={resultViews.map((view) => ({
          to: to(view),
          label: t(labels[view]),
          current: view === current,
          state: { searchKey },
        }))}
      />
      <div className={styles.profile}>
        <ProfilePicker />
      </div>
    </div>
  )
}
