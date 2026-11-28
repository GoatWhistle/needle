import { useId } from "react"
import { type GapDecision, useConfirmedGaps, useExportGaps } from "@/entities/search-analytics"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { Button, Card, EmptyState, SectionHeader } from "@/shared/ui"
import { ReportContent } from "../report-content/report-content"
import styles from "./assortment-gaps.module.css"

function GapRow({ gap }: { readonly gap: GapDecision }) {
  const { t } = useTranslation()
  const id = useId()
  const { integer, dateTime } = useFormatters()
  return (
    <Card as="article" className={styles.gap}>
      <SectionHeader as="h3" id={id} title={<bdi>{gap.group_key}</bdi>} />
      <div className={styles.fields}>
        <dl>
          <dt>{t("staff:gaps.queries")}</dt>
          <dd>
            <ul className={styles.queries}>
              {gap.queries.map((query) => (
                <li key={query}>
                  <bdi>{query}</bdi>
                </li>
              ))}
            </ul>
          </dd>
        </dl>
        <dl>
          <dt>{t("staff:gaps.period")}</dt>
          <dd>
            {t("staff:gaps.timeRange", {
              start: dateTime(gap.first_search_at),
              end: dateTime(gap.last_search_at),
            })}
          </dd>
          <dt>{t("staff:gaps.sessions")}</dt>
          <dd>{integer(gap.sessions)}</dd>
          <dt>{t("staff:gaps.searches")}</dt>
          <dd>{integer(gap.searches)}</dd>
        </dl>
        <dl>
          <dt>{t("staff:gaps.basis")}</dt>
          <dd dir="auto">{gap.basis}</dd>
          <dt>{t("staff:gaps.decidedAt")}</dt>
          <dd>
            <time dateTime={gap.decided_at}>{dateTime(gap.decided_at)}</time>
          </dd>
        </dl>
      </div>
    </Card>
  )
}

export function AssortmentGaps({ synthetic }: { readonly synthetic: boolean }) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const gaps = useConfirmedGaps(synthetic)
  const csv = useExportGaps(synthetic)
  return (
    <section className={styles.section} aria-labelledby="confirmed-gaps">
      <header className={styles.heading}>
        <SectionHeader id="confirmed-gaps" title={t("staff:gaps.confirmed")} />
        <Button
          icon="download"
          variant="secondary"
          pending={csv.isPending}
          disabled={!gaps.data?.length}
          onClick={() => csv.mutate()}
        >
          {t("staff:gaps.export")}
        </Button>
      </header>
      {csv.isError && <p role="alert">{errorText(csv.error)}</p>}
      <ReportContent result={gaps}>
        {(items) =>
          items.length ? (
            <div className={styles.results}>
              {items.map((gap) => (
                <GapRow key={gap.group_key} gap={gap} />
              ))}
            </div>
          ) : (
            <EmptyState
              icon="documents"
              title={t("staff:gaps.empty")}
              description={t("staff:gaps.emptyHint")}
            />
          )
        }
      </ReportContent>
    </section>
  )
}
