import type { Product, SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import { StatusBadge } from "@/shared/ui"
import styles from "./license-conditions.module.css"

export function LicenseConditions({
  constraints,
}: {
  constraints: SearchResult["intent"]["constraints"]
}) {
  const { t } = useTranslation()
  const purchase = constraints?.purchase ?? []
  const capacity = constraints?.capacity ?? []
  if (!purchase.length && !capacity.length) return null

  return (
    <ul className={styles.conditions} aria-label={t("search:licenseConditions")}>
      {purchase.map(({ mode, source }) => (
        <li key={mode}>
          <StatusBadge>
            {source ? t(`search:purchaseModes.${mode}`) : t("search:defaultPurchase")}
          </StatusBadge>
        </li>
      ))}
      {capacity.map(({ minimum, unit }) => (
        <li key={unit}>
          <StatusBadge>{t(`search:capacity.${unit}`, { count: minimum })}</StatusBadge>
        </li>
      ))}
    </ul>
  )
}

export function LicenseChecks({ checks }: { checks: Product["constraint_checks"] }) {
  const { t } = useTranslation()
  if (!checks?.length) return null

  return (
    <dl className={styles.checks}>
      {checks.map((check) => (
        <div key={`${check.field}-${check.purchase ?? ""}`}>
          <dt>{t(`search:licenseFields.${check.field}`)}</dt>
          <dd>
            {check.state === "verified" && check.evidence ? (
              <span lang="ru">{check.evidence}</span>
            ) : (
              t("search:licenseUnknown")
            )}
          </dd>
        </div>
      ))}
    </dl>
  )
}
