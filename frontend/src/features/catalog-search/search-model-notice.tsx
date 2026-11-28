import type { SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import { Banner } from "@/shared/ui"

const fallbackMessages = {
  model_disabled: "search:modelDisabled",
  timeout: "search:modelTimeout",
  provider_failure: "search:modelUnavailable",
  invalid_output: "search:modelInvalid",
  abstain: "search:modelAbstain",
  cache_miss: "search:cacheMiss",
  ungrounded: "search:modelUngrounded",
  no_candidates: "search:modelNoCandidates",
} as const

export function SearchModelNotice({ trace }: { readonly trace: SearchResult["trace"] }) {
  const { t } = useTranslation()
  const fallback = fallbackMessages[trace.model_fallback as keyof typeof fallbackMessages]
  if (fallback) {
    return (
      <Banner
        title={t("search:modelRulesResult")}
        tone={trace.model_fallback === "model_disabled" ? "neutral" : "warning"}
        live="polite"
      >
        {t(fallback)}
      </Banner>
    )
  }
  if (Array.isArray(trace.model_selected_ids) && trace.model_selected_ids.length > 0) {
    return <Banner title={t("search:modelSelectedResult")} />
  }
  return null
}
