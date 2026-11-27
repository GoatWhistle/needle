import type { Proposal } from "@/entities/search-analytics"
import { useTranslation } from "@/shared/i18n"
import styles from "./proposal-queue.module.css"

const measures = {
  cluster: "staff:proposals.cluster",
  reference_first: "staff:proposals.first",
  acceptable_slots: "staff:proposals.slots",
} as const

function list(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : []
}

export function ProposalEvidence({ evidence }: { evidence: Proposal["evidence"] }) {
  const { t } = useTranslation()
  const preview = evidence.preview
  return (
    <>
      <table className={styles.scores}>
        <caption>{t("staff:proof.independent")}</caption>
        <thead>
          <tr>
            {(["metric", "before", "after", "delta"] as const).map((key) => (
              <th scope="col" key={key}>
                {t(`staff:proof.${key}`)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {Object.entries(measures).map(([key, label]) => {
            const value = evidence[key as keyof typeof measures]
            if (!value) return null
            const delta = value.after - value.before
            return (
              <tr key={key}>
                <th scope="row">{t(label)}</th>
                <td>
                  {t("staff:proof.count", {
                    value: value.before,
                    total: value.total,
                  })}
                </td>
                <td>
                  {t("staff:proof.count", {
                    value: value.after,
                    total: value.total,
                  })}
                </td>
                <td data-direction={Math.sign(delta)}>
                  {delta > 0 ? "+" : ""}
                  {delta}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
      {Array.isArray(evidence.regressions) && (
        <p>{t("staff:proof.regressions", { count: evidence.regressions.length })}</p>
      )}
      {typeof preview === "object" &&
        preview !== null &&
        "query" in preview &&
        typeof preview.query === "string" && (
          <section>
            <strong>{t("staff:proof.preview", { query: preview.query })}</strong>
            <div className={styles.preview}>
              {(["before", "after"] as const).map((side) => {
                const names = list(Reflect.get(preview, side))
                return (
                  <div key={side}>
                    <b>{t(`staff:proof.${side}`)}</b>
                    {names.length ? (
                      <ol>
                        {names.map((name) => (
                          <li key={name}>{name}</li>
                        ))}
                      </ol>
                    ) : (
                      <p>{t("staff:proof.noProducts")}</p>
                    )}
                  </div>
                )
              })}
            </div>
          </section>
        )}
    </>
  )
}
