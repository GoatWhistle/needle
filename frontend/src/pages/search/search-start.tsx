import { Link } from "react-router"
import { CatalogCategories } from "@/features/catalog-browse/catalog-shortcuts"
import { HomeCatalogue } from "@/features/catalog-browse/home-catalogue"
import { StoreCampaigns } from "@/features/catalog-browse/store-campaigns"
import { SearchComparison } from "@/features/search-comparison/search-comparison"
import { useTranslation } from "@/shared/i18n"
import { useTheme } from "@/shared/theme"
import { Icon } from "@/shared/ui"
import styles from "./search-start.module.css"

const examples = ["layout", "server", "edition"] as const

export function SearchStart({
  catalogUrl,
  customerId,
  onSearch,
  comparison,
  onExample,
}: {
  readonly catalogUrl: string
  readonly customerId: number | null
  readonly onSearch: (query: string) => void
  readonly comparison: string
  readonly onExample: (query: string) => void
}) {
  const { t } = useTranslation()
  const { theme } = useTheme()
  const brand = (
    <img
      className={styles.needle}
      src={`/brand/lockup-${theme}.svg`}
      alt={t("common:app.name")}
      width={427}
      height={98}
    />
  )
  const home = customerId === null ? "/search" : `/search?profile=${customerId}`
  return (
    <div className={styles.workspace} data-search-home>
      <h1 className="visually-hidden" tabIndex={-1}>
        {t("search:start.title")}
      </h1>
      <div className={styles.navigation}>
        <CatalogCategories inline onSearch={onSearch} />
        <nav className={styles.partner} aria-label={t("search:start.store")}>
          <a
            className={styles.quietLink}
            href="https://store.softline.ru/b2b/"
            target="_blank"
            rel="noreferrer"
          >
            {t("search:start.business")}
          </a>
          <a
            className={styles.quietLink}
            href="https://store.softline.ru/delivery_info/"
            target="_blank"
            rel="noreferrer"
          >
            {t("search:start.delivery")}
          </a>
          <a
            className={styles.quietLink}
            href="https://store.softline.ru/contacts/"
            target="_blank"
            rel="noreferrer"
          >
            {t("search:start.contacts")}
          </a>
        </nav>
      </div>
      {comparison ? (
        <div className={styles.comparison}>
          <div className={styles.returnBar}>
            {brand}
            <Link className={styles.quietLink} to={home} viewTransition>
              {t("common:action.home")} <Icon name="arrow-right" size="sm" />
            </Link>
          </div>
          <SearchComparison
            customerId={customerId}
            onSearch={onSearch}
            comparison={comparison}
            onExample={onExample}
          />
        </div>
      ) : (
        <>
          <StoreCampaigns onSearch={onSearch} />
          <nav className={styles.examples} aria-label={t("search:lab.title")}>
            <div className={styles.intro}>
              {brand}
              <span className={styles.exampleLabel}>{t("search:start.tryNeedle")}</span>
            </div>
            <div className={styles.queries}>
              {examples.map((key) => {
                const query = t(`search:lab.queries.${key}`, { lng: "ru" })
                const params = new URLSearchParams({ compare: query })
                if (customerId !== null) params.set("profile", String(customerId))
                return (
                  <Link
                    className={styles.queryLink}
                    key={key}
                    to={`/search?${params}`}
                    viewTransition
                  >
                    <span className={styles.linkCopy}>
                      <strong>{t(`search:lab.labels.${key}`)}</strong>
                      <span lang="ru">{query}</span>
                    </span>
                    <Icon name="arrow-right" size="sm" />
                  </Link>
                )
              })}
            </div>
          </nav>
        </>
      )}
      <HomeCatalogue customerId={customerId} catalogUrl={catalogUrl} />
    </div>
  )
}
