import { CatalogCategories } from "@/features/catalog-browse/catalog-shortcuts"
import { HomeCatalogue } from "@/features/catalog-browse/home-catalogue"
import { QueryLedger } from "@/features/search-comparison/query-ledger"
import { useTranslation } from "@/shared/i18n"
import { ProfilePicker } from "./profile-picker"
import styles from "./search-start.module.css"

export function SearchStart({
  catalogUrl,
  customerId,
  fieldRef,
  onSearch,
}: {
  readonly catalogUrl: string
  readonly customerId: number | null
  readonly fieldRef: (slot: HTMLDivElement | null) => void
  readonly onSearch: (query: string) => void
}) {
  const { t } = useTranslation()
  return (
    <div className={styles.workspace} data-search-home>
      <div className={styles.hero}>
        <h1 className={styles.headline} tabIndex={-1}>
          {t("search:start.headline")}
        </h1>
        <p className={styles.lede}>{t("search:start.lede")}</p>
        <div ref={fieldRef} className={styles.field} />
      </div>
      <QueryLedger customerId={customerId} />
      <CatalogCategories inline onSearch={onSearch} />
      <HomeCatalogue customerId={customerId} catalogUrl={catalogUrl} tools={<ProfilePicker />} />
    </div>
  )
}
