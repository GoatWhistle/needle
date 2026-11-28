import { useQuery } from "@tanstack/react-query"
import { Link } from "react-router"
import { storePreview } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { ErrorState, Icon, Skeleton } from "@/shared/ui"
import styles from "./query-ledger.module.css"
import { readingOf } from "./query-reading"

interface QueryRowProps {
  readonly label: string
  readonly query: string
  readonly customerId: number | null
}

export function QueryRow({ label, query, customerId }: QueryRowProps) {
  const { t } = useTranslation()
  const format = useFormatters()
  const errorText = useErrorText()
  const preview = useQuery({
    queryKey: ["query-example", query, customerId],
    queryFn: ({ signal }) => storePreview(query, customerId, signal),
    staleTime: Number.POSITIVE_INFINITY,
    retry: false,
  })
  const params = new URLSearchParams({ q: query })
  if (customerId !== null) params.set("profile", String(customerId))
  const result = preview.data
  const first = result?.groups.flatMap((group) => group.products)[0]
  const reading = result ? readingOf(result) : null
  return (
    <>
      <Link className={styles.row} to={`/search?${params}`} viewTransition>
        <span className={styles.typed}>
          <span className={styles.note}>{label}</span>
          <strong lang="ru">{query}</strong>
        </span>
        <span className={styles.read}>
          {preview.isPending && <Skeleton lines={2} />}
          {reading && (
            <>
              <span className="visually-hidden">{t("search:ledger.read")}</span>
              {reading.capacity ? (
                <strong>
                  {t(`search:capacity.${reading.capacity.unit}`, {
                    count: reading.capacity.minimum,
                  })}
                </strong>
              ) : (
                <strong lang="ru">{reading.text}</strong>
              )}
              <span className={styles.note}>{t(reading.note)}</span>
            </>
          )}
        </span>
        <span className={styles.found}>
          {preview.isPending && <Skeleton lines={2} />}
          {first && (
            <>
              <span className="visually-hidden">{t("search:ledger.found")}</span>
              <span className={styles.thumb}>
                <CatalogCover vendor={first.vendor} url={first.picture_url} />
              </span>
              <span className={styles.name} lang="ru">
                {first.name}
              </span>
              <strong className={styles.price}>
                {first.available && first.role !== "requested" && first.price_kopecks > 0
                  ? format.money(first.price_kopecks / 100, "RUB")
                  : t("search:quote")}
              </strong>
            </>
          )}
          {result && !first && <span>{t("search:empty")}</span>}
        </span>
        <Icon name="arrow-right" size="sm" className={styles.go} />
      </Link>
      {preview.isError && (
        <ErrorState
          title={t("search:searchError")}
          description={errorText(preview.error)}
          onRetry={() => void preview.refetch()}
        />
      )}
    </>
  )
}
