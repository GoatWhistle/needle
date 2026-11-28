import type { Proposal } from "@/entities/search-analytics"
import { useTranslation } from "@/shared/i18n"
import { Diagnosis } from "./diagnosis"
import styles from "./proposal-card.module.css"
import { ProposalEvidence } from "./proposal-evidence"

export function ProposalDetails({ proposal }: { readonly proposal: Proposal }) {
  const { t } = useTranslation()
  const { evidence } = proposal
  const queries =
    evidence.query_counts && typeof evidence.query_counts === "object"
      ? Object.entries(evidence.query_counts)
      : []
  return (
    <div className={styles.details}>
      <div className={styles.proof}>
        {typeof evidence.sample_size === "number" && (
          <p>{t("staff:proposals.sample", { count: evidence.sample_size })}</p>
        )}
        <ProposalEvidence evidence={evidence} />
      </div>
      <div className={styles.origin}>
        <strong>{t("staff:diagnosis.original")}</strong>
        {queries.length > 0 && (
          <ul>
            {queries.map(([query, count]) => (
              <li key={query}>{t("staff:proof.frequency", { query, count: Number(count) })}</li>
            ))}
          </ul>
        )}
        {Array.isArray(evidence.observations) && (
          <p>{t("staff:proposals.followups", { count: evidence.observations.length })}</p>
        )}
        <Diagnosis value={evidence.diagnosis} />
      </div>
    </div>
  )
}
