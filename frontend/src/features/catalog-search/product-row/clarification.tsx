import type { Product, RequestedConditions } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import styles from "./product-row.module.css"

export function Clarification({
  product,
  requested,
}: {
  readonly product: Product
  readonly requested: RequestedConditions
}) {
  const { t } = useTranslation()
  const { integer, money, list } = useFormatters()
  const checks = product.constraint_checks ?? []
  const unresolved = checks.filter((check) => check.state !== "verified")
  const capacity = requested?.capacity?.find((item) =>
    unresolved.some((check) => item.unit === check.field),
  )
  const listed = product.listed_capacity
  const need = capacity ? t(`search:quantity.${capacity.unit}`, { count: capacity.minimum }) : ""
  const quote = listed ? t(`search:quantity.${listed.unit}`, { count: listed.count }) : ""
  const reason =
    need && quote
      ? t("search:clarification.quantities", { listed: quote, requested: need })
      : need
        ? t("search:clarification.capacity", { requested: need })
        : t("search:clarification.fields", {
            fields: list(unresolved.map((check) => t(`search:licenseFields.${check.field}`))),
          })
  const linear = capacity && listed?.unit === capacity.unit && listed.linear_price
  return (
    <p className={styles.mismatch}>
      {reason}{" "}
      {linear
        ? t("search:clarification.estimate", {
            price: money((product.price_kopecks * capacity.minimum) / 100, "RUB"),
            count: integer(capacity.minimum),
          })
        : t("search:clarification.listedPrice")}
    </p>
  )
}
