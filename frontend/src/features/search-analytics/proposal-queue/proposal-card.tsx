import { useEffect, useId, useRef } from "react"
import { type Proposal, useReviewProposal } from "@/entities/search-analytics"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, Card, Icon, StatusBadge } from "@/shared/ui"
import styles from "./proposal-card.module.css"
import { ProposalDetails } from "./proposal-details"
import { verdictOf } from "./proposal-verdict"

const tones = { gain: "success", regressions: "warning", same: "neutral" } as const
const verdictLabels = {
  gain: "staff:card.gain",
  regressions: "staff:card.regressions",
  same: "staff:card.same",
} as const

interface ProposalCardProps {
  readonly proposal: Proposal
  readonly open: boolean
  readonly onReviewed: (proposal: Proposal) => void
  readonly onToggle: () => void
}

export function ProposalCard({ proposal, open, onReviewed, onToggle }: ProposalCardProps) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const review = useReviewProposal(onReviewed)
  const occupied = proposal.evidence.dictionary_conflict === true
  const panel = useId()
  const anchor = useRef<HTMLDivElement>(null)
  const target = proposal.evidence.target_name ?? String(proposal.family_id ?? "")
  const verdict = verdictOf(proposal.evidence)
  useEffect(() => {
    if (open) anchor.current?.closest("article")?.scrollIntoView({ block: "start" })
  }, [open])
  return (
    <Card
      as="article"
      className={open ? styles.open : styles.card}
      title={
        <Button
          variant="ghost"
          className={styles.toggle}
          aria-expanded={open}
          aria-controls={panel}
          onClick={onToggle}
        >
          <span className={styles.pair}>
            <span className={styles.typed}>
              {proposal.synonym_text ?? proposal.gap_description}
            </span>
            {proposal.synonym_text && target && (
              <span className={styles.target}>
                <Icon name="arrow-right" size="sm" />
                <span lang="ru">{target}</span>
              </span>
            )}
          </span>
        </Button>
      }
    >
      <div className={styles.facts} ref={anchor}>
        <StatusBadge tone={occupied ? "warning" : tones[verdict.kind]}>
          {occupied
            ? t("staff:proposals.occupied")
            : t(verdictLabels[verdict.kind], { count: verdict.count })}
        </StatusBadge>
        <span className={styles.count}>
          {t("staff:proposals.observations", { count: proposal.search_count })}
        </span>
      </div>
      <div className={styles.actions}>
        <Button
          size="compact"
          icon="check"
          onClick={() => review.mutate({ id: proposal.id, decision: "accept" })}
          disabled={occupied}
          pending={review.isPending && review.variables.decision === "accept"}
        >
          {t("staff:proposals.accept")}
        </Button>
        <Button
          size="compact"
          variant="ghost"
          onClick={() => review.mutate({ id: proposal.id, decision: "reject" })}
          disabled={review.isPending && review.variables.decision === "accept"}
          pending={review.isPending && review.variables.decision === "reject"}
        >
          {t("staff:proposals.reject")}
        </Button>
        <span className={styles.more} aria-hidden="true">
          {t(open ? "staff:card.less" : "staff:card.more")}
          <Icon name="arrow-down-right" size="sm" />
        </span>
      </div>
      {review.isPending && (
        <p role="status">
          {t(
            review.variables.decision === "accept"
              ? "staff:proposals.applying"
              : "staff:proposals.rejecting",
          )}
        </p>
      )}
      {review.isError && <p role="alert">{errorText(review.error)}</p>}
      <div id={panel} hidden={!open}>
        {open && <ProposalDetails proposal={proposal} />}
      </div>
    </Card>
  )
}
