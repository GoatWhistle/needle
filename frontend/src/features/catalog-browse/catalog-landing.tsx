import { useInfiniteQuery } from "@tanstack/react-query"
import { type ReactNode, useState } from "react"
import { browseCatalog, type CatalogOrder } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { Button, EmptyState, ErrorState, SectionHeader, Select, Skeleton } from "@/shared/ui"
import { CatalogCard } from "./catalog-card"
import styles from "./catalog-landing.module.css"

const orderLabels = {
  catalog: "search:sortCatalog",
  price_asc: "search:sortLow",
  price_desc: "search:sortHigh",
} as const

export function CatalogLanding({
  searchPanel,
  shortcuts,
  customerId,
}: {
  readonly searchPanel: ReactNode
  readonly shortcuts: ReactNode
  readonly customerId: number | null
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const errors = useErrorText()
  const [order, setOrder] = useState<CatalogOrder>("catalog")
  const catalog = useInfiniteQuery({
    queryKey: ["catalog-browse", order, customerId],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) => browseCatalog(pageParam, order, customerId, signal),
    getNextPageParam: (last, _pages, offset) => {
      const next = offset + last.items.length
      return last.items.length > 0 && next < last.total ? next : undefined
    },
    staleTime: Infinity,
  })
  const items = catalog.data?.pages.flatMap((page) => page.items) ?? []
  const total = catalog.data?.pages[0]?.total
  return (
    <>
      <section className={styles.hero}>
        <div className={styles.scenery} aria-hidden="true">
          {catalog.data?.pages[0]?.featured.map((item) => (
            <div className={styles.jacket} key={item.family_id}>
              <CatalogCover url={item.picture_url} vendor={item.vendor} eager />
              <span className={styles.caption} lang="ru">
                {item.name}
              </span>
            </div>
          ))}
        </div>
        <div className={styles.search}>{searchPanel}</div>
      </section>
      {shortcuts}
      <section className={styles.shelf} aria-labelledby="catalog-heading">
        <div className={styles.toolbar}>
          <div className={styles.heading}>
            <SectionHeader id="catalog-heading" title={t("search:catalogHeading")} />
            {total !== undefined && <span>{format.integer(total)}</span>}
          </div>
          <Select
            label={t("search:catalogOrder")}
            value={order}
            onChange={(value) => {
              if (value in orderLabels) setOrder(value as CatalogOrder)
            }}
            options={Object.entries(orderLabels).map(([value, key]) => ({ value, label: t(key) }))}
          />
        </div>
        {catalog.data?.pages[0]?.personalized && (
          <p className={styles.reason}>
            {t(order === "catalog" ? "search:personalOrder" : "search:personalPrice")}
          </p>
        )}
        {catalog.isPending && <Skeleton lines={4} />}
        {items.length > 0 && (
          <div className={styles.grid}>
            {items.map((item) => (
              <CatalogCard key={item.family_id} item={item} />
            ))}
          </div>
        )}
        {catalog.isError && (
          <ErrorState
            title={t("search:catalogError")}
            description={errors(catalog.error)}
            onRetry={() =>
              void (catalog.isFetchNextPageError ? catalog.fetchNextPage() : catalog.refetch())
            }
          />
        )}
        {total === 0 && <EmptyState icon="empty" title={t("search:catalogEmpty")} />}
        {catalog.hasNextPage && !catalog.isFetchNextPageError && (
          <Button
            className={styles.more}
            variant="secondary"
            pending={catalog.isFetchingNextPage}
            disabled={catalog.isFetchingNextPage}
            onClick={() => void catalog.fetchNextPage()}
          >
            {t("search:loadMore")}
          </Button>
        )}
      </section>
    </>
  )
}
