import type { SearchResult } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import { Meter } from "@/shared/ui/data-display/meter/meter"
import styles from "./trace-details.module.css"
import { recordedSteps, type TraceStep } from "./trace-steps"

const titles = {
  intent: "search:traceIntent",
  category_scope: "search:traceScope",
  initial_assembly: "search:traceInitial",
  literal_bm25: "search:traceLiteral",
  named_products: "search:traceNamed",
  buyer_context: "search:traceBuyer",
  intent_refinement: "search:traceRefinement",
  candidate_judge: "search:traceJudge",
  baseline_bm25: "search:traceBaseline",
  hybrid_retrieval: "search:traceRetrieval",
  ranking: "search:traceRanking",
  assembly: "search:traceAssembly",
  license_verification: "search:traceLicence",
} as const
const counts = [
  "lexical",
  "semantic",
  "fused",
  "groups",
  "candidates",
  "verified",
  "unknown",
  "mismatch",
  "available",
  "blocks",
  "model_calls",
  "input_tokens",
  "output_tokens",
] as const

const reasons = {
  cache_miss: "search:cacheMiss",
  provider_failure: "search:modelUnavailable",
  timeout: "search:modelTimeout",
  ungrounded: "search:modelUngrounded",
} as const

function StepSource({ step }: { step: Record<string, unknown> }) {
  const { t } = useTranslation()
  const reason = reasons[step.reason as keyof typeof reasons]
  return (
    <>
      {step.source === "rules" && <span>{t("search:rules")}</span>}
      {step.source === "rules" && typeof step.model_calls === "number" && step.model_calls > 0 && (
        <span>{t("search:modelAttempt")}</span>
      )}
      {step.cached === true && <span>{t("search:cacheHit")}</span>}
      {step.cached === false && step.source === "model" && <span>{t("search:modelLive")}</span>}
      {step.cached === undefined && step.source === "model" && <span>{t("search:model")}</span>}
      {typeof step.model === "string" && <span>{step.model}</span>}
      {reason && <span>{t(reason)}</span>}
    </>
  )
}

function elapsedOf(step: TraceStep) {
  const value = step.task_ms ?? step.duration_ms
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : undefined
}

export function TraceDetails({ trace }: { readonly trace: SearchResult["trace"] }) {
  const { t } = useTranslation()
  const format = useFormatters()
  const recorded = recordedSteps(trace)
  const longest = Math.max(1, ...recorded.map((step) => elapsedOf(step) ?? 0))
  const occurrences = new Map<string, number>()
  const noTasks =
    (trace.model_mode === "live" || trace.model_mode === "cache_only") &&
    recorded.length > 0 &&
    recorded.every((step) => typeof step.model_calls !== "number")
  return (
    <div className={styles.details}>
      {noTasks && <p>{t("search:tasksSkipped")}</p>}
      {recorded.length > 0 && (
        <div className={styles.header} aria-hidden="true">
          <span>{t("search:traceColumns.stage")}</span>
          <span>{t("search:traceColumns.details")}</span>
          <span>{t("search:traceColumns.time")}</span>
        </div>
      )}
      <ol className={styles.steps} role="list">
        {recorded.map((step) => {
          const occurrence = (occurrences.get(step.name) ?? 0) + 1
          occurrences.set(step.name, occurrence)
          const key = titles[step.name as keyof typeof titles]
          const elapsed = elapsedOf(step)
          return (
            <li
              className={styles.step}
              key={`${step.name}-${occurrence}`}
              data-model={step.source === "model" || undefined}
            >
              <div className={styles.stage}>
                <strong>{key ? t(key) : step.name.replaceAll("_", " ")}</strong>
                <div className={styles.source}>
                  <StepSource step={step} />
                </div>
              </div>
              <div className={styles.metrics}>
                {typeof step.normalized === "string" && <span lang="ru">«{step.normalized}»</span>}
                {counts.map((field) => {
                  const value = step[field]
                  return (
                    typeof value === "number" && (
                      <span key={field}>
                        {t(`search:traceMetrics.${field}`)} <b>{format.integer(value)}</b>
                      </span>
                    )
                  )
                })}
              </div>
              {elapsed !== undefined && (
                <div className={styles.time}>
                  <span>
                    {elapsed >= 1000
                      ? t("search:traceSeconds", { value: format.number(elapsed / 1000, 2) })
                      : t("search:duration", { value: format.number(elapsed, 2) })}
                  </span>
                  <Meter aria-hidden="true" value={elapsed} max={longest} />
                </div>
              )}
            </li>
          )
        })}
      </ol>
      <p className={styles.note}>
        <Icon name="info" size="sm" />
        {t("search:synthetic")}
      </p>
    </div>
  )
}
