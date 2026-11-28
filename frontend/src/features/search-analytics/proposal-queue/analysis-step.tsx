import { useId, useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Button, Icon, StatusBadge } from "@/shared/ui"
import styles from "./analysis-steps.module.css"
import { Diagnosis, diagnosisMode, modeLabels, record } from "./diagnosis"
import { ProposalEvidence } from "./proposal-evidence"

export function AnalysisStep({ step }: { readonly step: Record<string, unknown> }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const panel = useId()
  const evidence = record(step.evidence)
  const sample = typeof evidence.sample_size === "number" ? evidence.sample_size : null
  return (
    <li className={styles.step}>
      <div className={styles.pair}>
        {typeof step.query === "string" && (
          <strong>
            <bdi>{step.query}</bdi>
          </strong>
        )}
        {typeof step.target_name === "string" && (
          <span>
            <Icon name="arrow-right" size="sm" />
            <bdi>{step.target_name}</bdi>
          </span>
        )}
      </div>
      <div className={styles.verdict}>
        {typeof step.verified === "boolean" && (
          <StatusBadge tone={step.verified ? "success" : "warning"}>
            {t(step.verified ? "staff:diagnosis.verified" : "staff:diagnosis.rejected")}
          </StatusBadge>
        )}
        {step.verdict === "selected" && <StatusBadge>{t("staff:proof.selected")}</StatusBadge>}
      </div>
      <div className={styles.origin}>
        <span>{t(modeLabels[diagnosisMode(step)])}</span>
        {typeof step.task_ms === "number" && step.task_ms > 0 && (
          <span>
            {t("staff:diagnosis.seconds", {
              seconds: step.task_ms / 1000,
              formatParams: { seconds: { maximumFractionDigits: 1 } },
            })}
          </span>
        )}
        {typeof step.cost_rub === "number" && step.cost_rub > 0 && (
          <span>
            {t("staff:proof.cost", {
              value: step.cost_rub,
              formatParams: { value: { maximumFractionDigits: 2 } },
            })}
          </span>
        )}
      </div>
      <Button
        variant="ghost"
        size="compact"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen(!open)}
      >
        {t(open ? "staff:card.less" : "staff:card.more")}
      </Button>
      <div className={styles.panel} id={panel} hidden={!open}>
        <Diagnosis value={step} />
        {open && sample !== null && (
          <>
            <p>{t("staff:proposals.sample", { count: sample })}</p>
            <ProposalEvidence evidence={evidence} />
          </>
        )}
      </div>
    </li>
  )
}
