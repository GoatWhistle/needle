import { useState } from "react"
import { Link } from "react-router"
import {
  type DecisionInput,
  type FamilyChoice,
  useRecordGapDecision,
} from "@/entities/search-analytics"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, SectionHeader, Select, TextField } from "@/shared/ui"
import styles from "./failure-detail.module.css"
import { FamilyPicker } from "./family-picker"

const outcomes = ["present", "absent_in_feed", "insufficient_data"] as const

interface DecisionFormProps {
  readonly scope: Parameters<typeof useRecordGapDecision>[0]
  readonly suggestedFamily: number | null
}

export function DecisionForm({ scope, suggestedFamily }: DecisionFormProps) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const [outcome, setOutcome] = useState<DecisionInput["outcome"] | undefined>()
  const [basis, setBasis] = useState("")
  const [family, setFamily] = useState<FamilyChoice | null>(null)
  const save = useRecordGapDecision(scope)
  const options = [
    { value: "", label: t("staff:gaps.chooseOutcome") },
    ...outcomes.map((value) => ({ value, label: t(`staff:gaps.outcomes.${value}`) })),
  ]
  const valid = Boolean(outcome && basis.trim() && (outcome !== "present" || family))
  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        if (valid && outcome && !save.isPending) {
          save.mutate(
            {
              outcome,
              basis: basis.trim(),
              family_id: outcome === "present" ? (family?.id ?? null) : null,
            },
            {
              onSuccess: () => {
                setBasis("")
                setOutcome(undefined)
                setFamily(null)
              },
            },
          )
        }
      }}
    >
      <SectionHeader as="h3" id="failure-decision" title={t("staff:gaps.record")} />
      <Select
        label={t("staff:gaps.outcome")}
        options={options}
        value={outcome ?? ""}
        disabled={save.isPending}
        onChange={(value) => setOutcome(outcomes.find((option) => option === value))}
      />
      {outcome === "present" && (
        <FamilyPicker
          selected={family}
          onSelect={setFamily}
          suggestedFamily={suggestedFamily}
          disabled={save.isPending}
        />
      )}
      <TextField
        label={t("staff:gaps.basis")}
        required
        maxLength={500}
        value={basis}
        disabled={save.isPending}
        onChange={(event) => setBasis(event.target.value)}
      />
      <div className={styles.actions}>
        <Button type="submit" icon="check" disabled={!valid} pending={save.isPending}>
          {t("staff:gaps.save")}
        </Button>
        <p role="status">
          {save.isError && errorText(save.error)}
          {save.isSuccess && t("staff:gaps.saved")}
        </p>
        {save.data?.outcome === "present" && (
          <Link to="/staff#staff-analyst">{t("staff:gaps.openProposals")}</Link>
        )}
        {save.data?.outcome === "absent_in_feed" && (
          <Link to="/staff#staff-gaps">{t("staff:gaps.openGaps")}</Link>
        )}
      </div>
    </form>
  )
}
