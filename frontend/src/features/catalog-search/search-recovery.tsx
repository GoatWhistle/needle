import { useQuery } from "@tanstack/react-query"
import { Link, useSearchParams } from "react-router"
import { type SearchResult, searchAlternatives } from "@/entities/catalog"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { ErrorState, Icon, SectionHeader, Skeleton } from "@/shared/ui"
import { buyerProfileId } from "./buyer-profile"
import styles from "./search-recovery.module.css"

export function SearchRecovery({
  result,
  title,
}: {
  readonly result: SearchResult
  readonly title: string
}) {
  const { t } = useTranslation()
  const error = useErrorText()
  const { integer } = useFormatters()
  const [params] = useSearchParams()
  const profile = buyerProfileId(params)
  const actions = useQuery({
    queryKey: ["search-alternatives", result.query, profile],
    queryFn: ({ signal }) => searchAlternatives(result.query, profile, signal),
  })
  const categories = actions.data?.filter((item) => item.kind === "category")
  const examples = actions.data?.filter((item) => item.kind === "example")
  const relaxed = actions.data?.find((item) => item.count !== null)
  function to(query: string) {
    const queryParams = new URLSearchParams({ q: query })
    if (profile !== null) queryParams.set("profile", String(profile))
    return `/search?${queryParams}`
  }

  return (
    <section className={styles.recovery} aria-labelledby="search-recovery">
      <SectionHeader id="search-recovery" title={title} as="h3" />
      {result.intent.platform && (
        <p>{t("search:recovery.platformReason", { platform: result.intent.platform })}</p>
      )}
      {actions.isPending && <Skeleton lines={2} />}
      {actions.isError && (
        <ErrorState
          title={t("search:recovery.error")}
          description={error(actions.error)}
          onRetry={() => void actions.refetch()}
        />
      )}
      {relaxed && relaxed.count !== null && (
        <Link className={styles.relax} to={to(relaxed.query)}>
          <Icon name="search" size="sm" />
          {t("search:recovery.try", { query: relaxed.query, count: integer(relaxed.count) })}
        </Link>
      )}
      {categories && categories.length > 0 && (
        <div>
          <SectionHeader id="recovery-categories" title={t("search:recovery.categories")} as="h3" />
          <ul className={styles.choices}>
            {categories.map((item) => (
              <li key={item.query}>
                <Link to={to(item.query)} className={styles.link} lang="ru">
                  {item.query}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      {examples && examples.length > 0 && (
        <div>
          <SectionHeader id="recovery-examples" title={t("search:recovery.examples")} as="h3" />
          <ul className={styles.choices}>
            {examples.map((item) => (
              <li key={item.query}>
                <Link to={to(item.query)} className={styles.link} lang="ru">
                  {item.query}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
