import type { Product, RequestedConditions } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import { Clarification } from "./clarification"
import styles from "./product-row.module.css"
import type { useRowFacts } from "./use-row-facts"

export function RowFacts({
  facts,
  product,
  requested,
}: {
  readonly facts: ReturnType<typeof useRowFacts>
  readonly product: Product
  readonly requested: RequestedConditions | undefined
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const names = (fields: ReturnType<typeof useRowFacts>["unknown"]) =>
    format.list(fields.map((field) => t(`search:licenseFields.${field}`)))
  if (requested) return <Clarification product={product} requested={requested} />
  return (
    <>
      {facts.chips.length > 0 && (
        <ul className={styles.chips}>
          {facts.chips.map((chip) => (
            <li key={`${chip.kind}-${chip.value}`}>
              {chip.kind === "licence" && facts.purchase ? (
                t(`search:purchaseModes.${facts.purchase}`)
              ) : (
                <span lang="ru">{chip.value}</span>
              )}
            </li>
          ))}
        </ul>
      )}
      {facts.mismatched.length > 0 && (
        <span className={styles.mismatch}>
          <Icon name="alert" size="sm" />
          {t("search:conditionsMismatch", { fields: names(facts.mismatched) })}
        </span>
      )}
      {facts.unknown.length > 0 && (
        <span className={styles.unknown} title={names(facts.unknown)}>
          <Icon name="info" size="sm" />
          {t("search:conditionsUnknown")}
          <span className="visually-hidden">{names(facts.unknown)}</span>
        </span>
      )}
    </>
  )
}
