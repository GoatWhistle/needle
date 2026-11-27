import { Link } from "react-router"
import { type EvaluationRun, useEvaluationRuns } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { EmptyState, Icon, SectionHeader } from "@/shared/ui"
import { MeasuredRatio } from "../measured-ratio/measured-ratio"
import { ReportContent } from "../report-content/report-content"
import styles from "./frozen-lead.module.css"

export function FrozenLead() {
  const runs = useEvaluationRuns()
  return <ReportContent result={runs}>{(items) => <FrozenResult runs={items} />}</ReportContent>
}

export function FrozenResult({ runs }: { readonly runs: readonly EvaluationRun[] }) {
  const { t } = useTranslation()
  const { date } = useFormatters()
  const latest = [...runs].sort((a, b) => b.run - a.run)[0]
  if (!latest) return <EmptyState icon="empty" title={t("staff:evaluation.noRuns")} />
  const byEngine = new Map(latest.engines.map((entry) => [entry.engine, entry]))
  return (
    <section className={styles.lead} aria-labelledby="benchmark-lead">
      <div className={styles.heading}>
        <SectionHeader id="benchmark-lead" title={t("staff:evaluation.referenceFirst")} />
        <Link to="/staff#staff-benchmarks">
          {t("staff:quality.details", { run: latest.run })}
          <Icon name="arrow-down-right" size="sm" />
        </Link>
      </div>
      <dl className={styles.engines}>
        {(["smart", "store", "baseline"] as const).map((engine) => {
          const rate = byEngine.get(engine)?.reference_first
          return (
            <div key={engine} data-primary={engine === "smart"}>
              <dt>{t(`staff:engines.${engine}`)}</dt>
              <dd>
                <MeasuredRatio
                  share={rate}
                  digits={0}
                  tone={engine === "smart" ? undefined : "neutral"}
                />
              </dd>
            </div>
          )
        })}
      </dl>
      <p>
        {t("staff:quality.frozen", {
          date: date(latest.completed_at),
          count: byEngine.get("smart")?.observed ?? 0,
        })}
      </p>
    </section>
  )
}
