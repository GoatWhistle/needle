import { useQuery } from "@tanstack/react-query"
import { Link, useSearchParams } from "react-router"
import { type SearchResult, searchAlternatives } from "@/entities/catalog"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { ErrorState, Icon, ScrollArea, SectionHeader, Skeleton } from "@/shared/ui"
import { buyerProfileId } from "./buyer-profile"
import { platformName } from "./platform-name"
import styles from "./search-recovery.module.css"

interface ChoiceRowProps {
  readonly id: string
  readonly title: string
  readonly queries: readonly string[]
  readonly to: (query: string) => string
}

const examples = ["layout", "name", "task", "capacity"] as const

function ChoiceRow({ id, title, queries, to }: ChoiceRowProps) {
  if (queries.length === 0) return null
  return (
    <div className={styles.row}>
      <p id={id} className={styles.label}>
        {title}
      </p>
      <ScrollArea axis="inline" label={title} className={styles.scroller}>
        <ul className={styles.choices} aria-labelledby={id}>
          {queries.map((query) => (
            <li key={query}>
              <Link to={to(query)} className={styles.chip} lang="ru">
                {query}
              </Link>
            </li>
          ))}
        </ul>
      </ScrollArea>
    </div>
  )
}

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
  const categories =
    actions.data?.filter((item) => item.kind === "category").map((item) => item.query) ?? []
  const relaxed = actions.data?.find((item) => item.count !== null)
  function to(query: string) {
    const queryParams = new URLSearchParams({ q: query })
    if (profile !== null) queryParams.set("profile", String(profile))
    return `/search?${queryParams}`
  }

  return (
    <section className={styles.recovery} aria-labelledby="search-recovery">
      <SectionHeader
        id="search-recovery"
        title={title}
        as="h3"
        description={
          result.intent.platform
            ? t("search:recovery.platformReason", {
                platform: platformName(result.intent.platform),
              })
            : undefined
        }
      />
      {actions.isPending && <Skeleton lines={2} />}
      {actions.isError && (
        <ErrorState
          title={t("search:recovery.error")}
          description={error(actions.error)}
          onRetry={() => void actions.refetch()}
        />
      )}
      {result.corrected_query && result.available_count === 0 && (
        <Link
          className={styles.relax}
          to={`/search?${new URLSearchParams({ q: result.query, literal: "1" })}`}
        >
          <Icon name="search" size="sm" />
          {t("search:searchLiteral", { query: result.query })}
        </Link>
      )}
      {relaxed && relaxed.count !== null && (
        <Link className={styles.relax} to={to(relaxed.query)}>
          <Icon name="search" size="sm" />
          {t("search:recovery.try", { query: relaxed.query, count: integer(relaxed.count) })}
        </Link>
      )}
      <ChoiceRow
        id="recovery-categories"
        title={t("search:recovery.categories")}
        queries={categories}
        to={to}
      />
      <ChoiceRow
        id="recovery-examples"
        title={t("search:recovery.examples")}
        queries={examples.map((key) => t(`search:lab.queries.${key}`, { lng: "ru" }))}
        to={to}
      />
    </section>
  )
}
