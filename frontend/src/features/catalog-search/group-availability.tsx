import type { ResultGroup } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import styles from "./results.module.css"

export function GroupAvailability({ group }: { group: ResultGroup }) {
  const { t } = useTranslation()
  const format = useFormatters()
  const sought = group.products.find((p) => p.role === "requested")
  if (sought) {
    const alternatives = group.products.filter((p) => p.role === "replacement").map((p) => p.name)
    return (
      <p className={styles.shortfall}>
        {t(alternatives.length ? "search:unavailableReplacements" : "search:unavailableSought", {
          name: sought.name,
          alternatives: format.list(alternatives),
        })}
      </p>
    )
  }
  if (group.vendor_fallback) {
    const { scope, name } = group.vendor_fallback
    return (
      <p className={styles.shortfall}>
        {t(scope === "ecosystem" ? "search:ecosystemFallback" : "search:vendorFallback", { name })}
      </p>
    )
  }
  return group.shortfall > 0 ? (
    <p className={styles.shortfall}>{t("search:shortfall", { count: group.shortfall })}</p>
  ) : null
}
