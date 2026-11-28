import { type ReactNode, useState } from "react"
import { Link, useLocation } from "react-router"
import {
  useAnalysis,
  useClusterAnalysis,
  useProposals,
  useReviewProposal,
} from "@/entities/search-analytics"
import { useAnalysisAttempts } from "@/entities/search-analytics/analysis-attempts"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, Disclosure } from "@/shared/ui"
import { ReportContent } from "../report-content/report-content"
import { SectionToolbar } from "../section-toolbar/section-toolbar"
import { AnalysisSteps } from "./diagnosis"
import { ProposalCard } from "./proposal-card"
import styles from "./proposal-queue.module.css"

interface ProposalQueueProps {
  readonly synthetic: boolean
  readonly days: number
  readonly filters?: ReactNode
}

export function ProposalQueue({ synthetic, days, filters }: ProposalQueueProps) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const proposals = useProposals(synthetic)
  const history = useAnalysisAttempts(synthetic)
  const { state } = useLocation()
  const selected: string[] = Array.isArray(state?.failureKeys)
    ? state.failureKeys.filter((key: unknown) => typeof key === "string")
    : []
  const queue = useAnalysis(synthetic, days)
  const selectedAnalysis = useClusterAnalysis(synthetic, days)
  const analysis = selected.length > 0 ? selectedAnalysis : queue
  const review = useReviewProposal()
  const reviewed = review.data
  const [opened, setOpened] = useState<number | null>(null)
  return (
    <section
      id="proposal-review"
      tabIndex={-1}
      className={styles.queue}
      aria-labelledby="proposal-heading"
    >
      <SectionToolbar id="proposal-heading" title={t("staff:reviewQueue")}>
        {filters}
        <Button
          icon="frame"
          onClick={() => {
            review.reset()
            if (selected.length > 0) selectedAnalysis.mutate(selected)
            else queue.mutate()
          }}
          disabled={analysis.isPending || review.isPending}
        >
          {t(analysis.isPending ? "staff:proposals.analyzing" : "staff:proposals.analyze")}
        </Button>
      </SectionToolbar>
      <p className={styles.source}>
        {t(synthetic ? "staff:proposals.syntheticSource" : "staff:proposals.liveSource")}
      </p>
      {selected.length > 0 && (
        <p>{t("staff:failures.selectedForAnalyst", { count: selected.length })}</p>
      )}
      <p aria-live="polite" className={styles.feedback}>
        {analysis.isError || review.isError ? errorText(analysis.error ?? review.error) : null}
        {analysis.isSuccess &&
          !reviewed &&
          t("staff:proposals.summary", {
            count: analysis.data.created,
            checked: analysis.data.checked,
          })}
        {reviewed &&
          t(
            reviewed.status === "accepted"
              ? "staff:proposals.accepted"
              : "staff:proposals.rejected",
          )}
      </p>
      {history.data && history.data.length > 0 && (
        <Disclosure lazy label={t("staff:proof.history", { count: history.data.length })}>
          <AnalysisSteps steps={history.data} />
        </Disclosure>
      )}
      {history.isError && <p role="status">{errorText(history.error)}</p>}
      {reviewed?.status === "accepted" && reviewed.synonym_text && (
        <Link to={`/search?${new URLSearchParams({ q: reviewed.synonym_text })}`}>
          {t("staff:proposals.checkQuery", { query: reviewed.synonym_text })}
        </Link>
      )}
      <ReportContent result={proposals}>
        {(items) =>
          items.length ? (
            <div className={styles.cards}>
              {items.map((proposal) => (
                <ProposalCard
                  key={proposal.id}
                  proposal={proposal}
                  open={opened === proposal.id}
                  onToggle={() => setOpened(opened === proposal.id ? null : proposal.id)}
                  pending={review.isPending || analysis.isPending}
                  review={(decision) => review.mutate({ id: proposal.id, decision })}
                />
              ))}
            </div>
          ) : (
            <p>{t("staff:proposals.empty")}</p>
          )
        }
      </ReportContent>
    </section>
  )
}
