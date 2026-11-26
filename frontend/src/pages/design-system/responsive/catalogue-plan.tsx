import { useTranslation } from "@/shared/i18n"
import styles from "./catalogue-plan.module.css"

export const VIEWPORTS = { phone: 375, tablet: 768, desktop: 1024, wide: 1440 } as const
export type Size = keyof typeof VIEWPORTS

function LicenceProof({ confirmed }: { readonly confirmed: boolean }) {
  const { t } = useTranslation()
  return (
    <div className={styles.proof}>
      <strong>
        {t(confirmed ? "responsive:confirmedProduct" : "responsive:unconfirmedProduct")}
      </strong>
      <span>
        {t(confirmed ? "responsive:confirmedPlatform" : "responsive:unconfirmedPlatform")}
      </span>
    </div>
  )
}

export function CataloguePlan({ size }: { readonly size: Size }) {
  const { t } = useTranslation()
  return (
    <figure className={styles.figure} data-size={size}>
      <div className={styles.plan}>
        <div className={styles.query}>
          <span>{t("responsive:queryLabel")}</span>
          <strong>{t("responsive:query")}</strong>
        </div>
        <div className={styles.exact}>
          <div className={styles.group}>{t("responsive:exact")}</div>
          <LicenceProof confirmed />
        </div>
        <div className={styles.alternative}>
          <div className={styles.group}>{t("responsive:alternative")}</div>
          <LicenceProof confirmed={false} />
        </div>
      </div>
      <figcaption className={styles.caption}>{t("responsive:caption")}</figcaption>
    </figure>
  )
}
