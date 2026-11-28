import { type ReactNode, useState } from "react"
import { Link } from "react-router"
import { useBrowseCatalog } from "@/entities/catalog/use-browse-catalog"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { staggerStyle, useLoadingIndicator } from "@/shared/motion"
import { EmptyState, ErrorState, Icon, SectionHeader } from "@/shared/ui"
import { CatalogCard, CatalogCardPlaceholder } from "./catalog-card"
import styles from "./home-catalogue.module.css"

const placeholders = Array.from({ length: 16 }, (_, index) => `shelf-slot-${index}`)

export function HomeCatalogue({
  customerId,
  catalogUrl,
  tools,
}: {
  readonly tools?: ReactNode
  readonly customerId: number | null
  readonly catalogUrl: string
}) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const catalog = useBrowseCatalog("catalog", customerId)
  const [entrance, setEntrance] = useState(() =>
    catalog.isPending && !document.querySelector(":focus-visible") ? { customerId } : null,
  )
  const page = catalog.data?.pages[0]
  const items = page?.items ?? []
  const featured = page?.featured ?? []
  const ordered = page?.personalized ? [...featured, ...items] : [...items, ...featured]
  const families = new Map(ordered.map((item) => [item.family_id, item]))
  const products = Array.from(families.values()).slice(0, 16)
  const loading = useLoadingIndicator({ pending: catalog.isPending, hasData: !!page })
  const waiting = !catalog.isError && (catalog.isPending || loading === "skeleton")
  const present = entrance?.customerId === customerId && catalog.isFetchedAfterMount

  return (
    <section className={styles.section} aria-labelledby="home-catalogue">
      <div className={styles.heading}>
        <SectionHeader id="home-catalogue" title={t("search:start.selection")} />
        {tools}
      </div>
      {waiting && (
        <ul className={styles.list} data-loading={loading} aria-hidden="true">
          {placeholders.map((key) => (
            <li key={key}>
              <CatalogCardPlaceholder />
            </li>
          ))}
        </ul>
      )}
      {catalog.isError && (
        <ErrorState
          title={t("search:catalogError")}
          description={errors(catalog.error)}
          onRetry={() => void catalog.refetch()}
        />
      )}
      {!waiting && products.length > 0 && (
        <ul className={styles.list} data-intro={present}>
          {products.map((item, index) => {
            const params = new URLSearchParams({ q: item.name })
            if (customerId !== null) params.set("profile", String(customerId))
            return (
              <li
                key={item.family_id}
                style={staggerStyle(Math.min(index, 2))}
                onAnimationEnd={
                  present && index === Math.min(2, products.length - 1)
                    ? (event) => {
                        if (event.target === event.currentTarget) setEntrance(null)
                      }
                    : undefined
                }
              >
                <CatalogCard item={item} searchTo={`/search?${params}`} />
              </li>
            )
          })}
        </ul>
      )}
      {!waiting && page && !products.length && (
        <EmptyState title={t("search:catalogEmpty")} icon="empty" />
      )}
      <Link className={styles.catalogLink} to={catalogUrl} viewTransition>
        {t("search:start.catalogue")} <Icon name="arrow-right" size="sm" />
      </Link>
    </section>
  )
}
