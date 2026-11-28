import { CatalogCategories } from "@/features/catalog-browse/catalog-shortcuts"
import { HomeCatalogue } from "@/features/catalog-browse/home-catalogue"
import { StoreCampaigns } from "@/features/catalog-browse/store-campaigns"
import { QueryExamples } from "@/features/search-comparison/query-examples"
import { useTranslation } from "@/shared/i18n"
import styles from "./search-start.module.css"

export function SearchStart({
  catalogUrl,
  customerId,
  onSearch,
}: {
  readonly catalogUrl: string
  readonly customerId: number | null
  readonly onSearch: (query: string) => void
}) {
  const { t } = useTranslation()
  return (
    <div className={styles.workspace} data-search-home>
      <h1 className="visually-hidden" tabIndex={-1}>
        {t("search:start.title")}
      </h1>
      <CatalogCategories inline onSearch={onSearch} />
      <StoreCampaigns onSearch={onSearch} />
      <QueryExamples customerId={customerId} />
      <HomeCatalogue customerId={customerId} catalogUrl={catalogUrl} />
    </div>
  )
}
