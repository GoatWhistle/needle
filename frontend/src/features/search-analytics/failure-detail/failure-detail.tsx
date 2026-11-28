import { useFailureGroup } from "@/entities/search-analytics"
import { useTranslation } from "@/shared/i18n"
import { Dialog } from "@/shared/ui"
import { ReportContent } from "../report-content/report-content"
import { DecisionForm } from "./decision-form"
import { GroupEvidence, GroupSuggestion } from "./group-evidence"

interface FailureDetailProps {
  readonly group: { readonly key: string; readonly query: string }
  readonly synthetic: boolean
  readonly days: number
  readonly open: boolean
  readonly onClose: () => void
}

export function FailureDetail({ group, synthetic, days, open, onClose }: FailureDetailProps) {
  const { t } = useTranslation()
  const scope = { group_key: group.key, synthetic, days }
  const result = useFailureGroup(scope)
  return (
    <Dialog
      open={open}
      onOpenChange={(next) => {
        if (!next) onClose()
      }}
      title={<bdi>{group.query}</bdi>}
      description={t("staff:gaps.detail")}
      closeLabel={t("staff:gaps.close")}
    >
      <ReportContent result={result}>
        {(detail) => (
          <>
            <GroupSuggestion detail={detail} />
            <DecisionForm scope={scope} suggestedFamily={detail.suggestion.family_id} />
            <GroupEvidence detail={detail} />
          </>
        )}
      </ReportContent>
    </Dialog>
  )
}
