import { useQuery } from "@tanstack/react-query"
import { Link } from "react-router"
import { previewSearch } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { Card, ErrorState, Icon, Skeleton } from "@/shared/ui"
import styles from "./query-examples.module.css"

interface QueryExampleProps {
  readonly label: string
  readonly query: string
  readonly customerId: number | null
}

export function QueryExample({ label, query, customerId }: QueryExampleProps) {
  const { t } = useTranslation()
  const format = useFormatters()
  const errorText = useErrorText()
  const preview = useQuery({
    queryKey: ["query-example", query, customerId],
    queryFn: ({ signal }) => previewSearch(query, customerId, signal),
    staleTime: Infinity,
    retry: false,
  })
  const params = new URLSearchParams({ q: query })
  if (customerId !== null) params.set("profile", String(customerId))
  const result = preview.data
  const first = result?.groups.flatMap((group) => group.products)[0]
  const capacity = result?.intent.constraints?.capacity ?? []
  return (
    <Card as="article" className={styles.example}>
      <Link className={styles.query} to={`/search?${params}`} viewTransition>
        <span className={styles.label}>{label}</span>
        <strong lang="ru">{query}</strong>
        <Icon name="arrow-right" size="sm" />
      </Link>
      {preview.isError && (
        <ErrorState
          title={t("search:searchError")}
          description={errorText(preview.error)}
          onRetry={() => void preview.refetch()}
        />
      )}
      {preview.isPending && <Skeleton lines={3} />}
      {result && (
        <>
          <p className={styles.understood}>
            <span>{t("search:understood.label")}</span>
            <strong lang="ru">{result.corrected_query?.text ?? result.intent.normalized}</strong>
            {capacity.map(({ minimum, unit }) => (
              <span key={unit}>{t(`search:capacity.${unit}`, { count: minimum })}</span>
            ))}
            {result.ambiguous && <span>{t("search:understood.meanings")}</span>}
          </p>
          {first ? (
            <div className={styles.first}>
              <span className={styles.thumb}>
                <CatalogCover vendor={first.vendor} url={first.picture_url} />
              </span>
              <span lang="ru">{first.name}</span>
              <strong>
                {first.price_kopecks > 0
                  ? format.money(first.price_kopecks / 100, "RUB")
                  : t("search:quote")}
              </strong>
            </div>
          ) : (
            <p>{t("search:empty")}</p>
          )}
        </>
      )}
    </Card>
  )
}
