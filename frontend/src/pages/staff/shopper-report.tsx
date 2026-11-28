import { useShopperMetrics } from "@/entities/search-analytics"
import { QueryList, ReportContent } from "@/features/search-analytics"
import { useDocumentTitle, useFormatters, useTranslation } from "@/shared/i18n"
import { Card, SectionHeader } from "@/shared/ui"
import styles from "./staff-page.module.css"

export function ShopperReport() {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  const metrics = useShopperMetrics()
  useDocumentTitle(t("staff:title"))
  return (
    <div className={styles.page}>
      <header className={styles.banner}>
        <div>
          <h1 className={styles.title}>{t("staff:title")}</h1>
          <p>{t("staff:samplePeriod")}</p>
        </div>
      </header>
      <ReportContent result={metrics}>
        {(data) => (
          <>
            <dl className={styles.measures}>
              {(
                [
                  [t("staff:activity.searches"), data.searches],
                  [t("staff:failedCount"), data.failed],
                  [t("staff:rephrases"), data.reformulations],
                ] as const
              ).map(([label, value]) => (
                <div key={label}>
                  <dt>{label}</dt>
                  <dd>{integer(value)}</dd>
                </div>
              ))}
            </dl>
            {(
              [
                [t("staff:activity.popular"), data.top_queries],
                [t("staff:activity.failed", { count: data.failed }), data.failed_queries],
              ] as const
            ).map(([label, queries], index) => (
              <Card key={label}>
                <SectionHeader id={`queries-${index}`} title={label} />
                <QueryList
                  label={label}
                  queryLabel={t("staff:activity.query")}
                  detailLabel={t("staff:activity.searches")}
                  rows={queries.map((q) => ({
                    id: q.query,
                    query: q.query,
                    detail: integer(q.count),
                  }))}
                />
              </Card>
            ))}
            {data.reformulation_examples.length > 0 && (
              <Card>
                <SectionHeader id="reformulations" title={t("staff:rephrases")} />
                <QueryList
                  label={t("staff:rephrases")}
                  queryLabel={t("staff:activity.query")}
                  detailLabel={t("staff:nextQuery")}
                  rows={data.reformulation_examples.map(([query = "", next = ""]) => ({
                    id: JSON.stringify([query, next]),
                    query,
                    detail: next,
                  }))}
                />
              </Card>
            )}
          </>
        )}
      </ReportContent>
    </div>
  )
}
