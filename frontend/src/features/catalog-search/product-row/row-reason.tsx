import type { Product } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { StatusBadge } from "@/shared/ui"
import styles from "./product-row.module.css"

const reasons = {
  exact: "search:reason.exact",
  replacement: "search:reason.replacement",
  substitute: "search:reason.replacement",
  alternative: "search:reason.alternative",
  complement: "search:reason.complement",
} as const

const dimensions = {
  os: "search:compatOs",
  platform: "search:compatPlatform",
  version: "search:compatVersion",
} as const

export function RowReason({
  product,
  analogOf,
  matched,
  showVerdict,
}: {
  readonly product: Product
  readonly analogOf?: string | undefined
  readonly matched: readonly string[]
  readonly showVerdict: boolean
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const inStock = product.in_stock ?? product.available
  const kind = product.role ?? product.verdict
  const key = reasons[kind as keyof typeof reasons]
  const named = analogOf && (kind === "replacement" || kind === "substitute")
  const compatible = Object.entries(product.compatibility?.matched ?? {})
  return (
    <>
      {!inStock && <StatusBadge>{t("search:outStock")}</StatusBadge>}
      {inStock && showVerdict && key && (
        <StatusBadge className={styles.reason} tone={kind === "exact" ? "success" : "neutral"}>
          {named ? t("search:reason.replacementFor", { name: analogOf }) : t(key)}
        </StatusBadge>
      )}
      {matched.map((value) => (
        <span className={styles.matched} key={value}>
          {t("search:matchedFact", { value })}
        </span>
      ))}
      {compatible.map(([field, values]) => (
        <span className={styles.compatible} key={field}>
          {dimensions[field as keyof typeof dimensions]
            ? t(dimensions[field as keyof typeof dimensions])
            : t("search:compatPlatform")}
          : <span lang="ru">{format.list(values)}</span>
        </span>
      ))}
    </>
  )
}
