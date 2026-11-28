import type { FailureGroup } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Banner, SectionHeader } from "@/shared/ui"
import styles from "./failure-detail.module.css"

export function GroupEvidence({ detail }: { readonly detail: FailureGroup }) {
  const { t } = useTranslation()
  const { integer, dateTime } = useFormatters()
  const decision = detail.decision
  const repeats = new Map<string, { followup: (typeof detail.followups)[number]; count: number }>()
  for (const followup of detail.followups) {
    const key = `${followup.from_query}/${followup.query}/${followup.clicked_family_id}`
    repeats.set(key, { followup, count: (repeats.get(key)?.count ?? 0) + 1 })
  }
  const grouped = [...repeats.values()]
  return (
    <div className={styles.evidence}>
      <SectionHeader as="h3" id="failure-queries" title={t("staff:gaps.queries")} />
      <p>{t("staff:gaps.demand", { sessions: detail.sessions, searches: detail.searches })}</p>
      <ul className={styles.list}>
        {Object.entries(detail.queries).map(([query, count]) => (
          <li key={query} className={styles.row}>
            <bdi>{query}</bdi>
            <span>{integer(count)}</span>
          </li>
        ))}
      </ul>
      <SectionHeader
        as="h3"
        id="failure-followups"
        title={t("staff:gaps.followups", { count: detail.followups.length })}
        description={t("staff:gaps.followupWindow")}
      />
      {detail.followups.length ? (
        <ul className={styles.list}>
          {grouped.map(({ followup, count }) => (
            <li
              key={`${followup.from_query}/${followup.query}/${followup.clicked_family_id}`}
              className={styles.followup}
            >
              <span>{t("staff:gaps.followupFrom", { query: followup.from_query })}</span>
              <strong>
                <bdi>{followup.query}</bdi>
                {count > 1 && <span> ×{integer(count)}</span>}
              </strong>
              <span>
                {followup.clicked_family_id === null
                  ? t("staff:gaps.noClick")
                  : t("staff:gaps.clicked", {
                      family: followup.clicked_family_name ?? integer(followup.clicked_family_id),
                    })}
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p>{t("staff:gaps.noFollowups")}</p>
      )}
      {decision && (
        <section className={styles.saved}>
          <SectionHeader as="h3" id="failure-current" title={t("staff:gaps.current")} />
          <p>
            <strong>{t(`staff:gaps.outcomes.${decision.outcome}`)}</strong>{" "}
            <time dateTime={decision.decided_at}>{dateTime(decision.decided_at)}</time>
          </p>
          <p dir="auto">{decision.basis}</p>
        </section>
      )}
    </div>
  )
}

export function GroupSuggestion({ detail }: { readonly detail: FailureGroup }) {
  const { t } = useTranslation()
  const suggestion = detail.suggestion
  return (
    <Banner tone="neutral" title={t("staff:gaps.suggestion")}>
      <strong>{t(`staff:gaps.outcomes.${suggestion.outcome}`)}</strong>
      <p>
        {t(`staff:gaps.reasons.${suggestion.reason}`, {
          name: suggestion.name ?? "",
          scope: suggestion.scope ?? "",
        })}
      </p>
    </Banner>
  )
}
