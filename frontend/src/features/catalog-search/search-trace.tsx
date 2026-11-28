import { useState } from "react"
import type { components } from "@/shared/api"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Button, Sheet } from "@/shared/ui"
import styles from "./search-trace.module.css"

const titles = {
  intent: "search:traceIntent",
  buyer_context: "search:traceBuyer",
  intent_refinement: "search:traceRefinement",
  candidate_judge: "search:traceJudge",
  baseline_bm25: "search:traceBaseline",
  hybrid_retrieval: "search:traceRetrieval",
  ranking: "search:traceRanking",
  assembly: "search:traceAssembly",
  license_verification: "search:traceLicence",
  model_read: "search:traceModelRead",
  model_select: "search:traceModelSelect",
  model_candidates: "search:traceModelCandidates",
  ground: "search:traceGround",
  model_grounded_results: "search:traceGroundedResults",
} as const
const counts = {
  model_calls: "search:modelCalls",
  lexical: "search:lexical",
  semantic: "search:semantic",
  fused: "search:fused",
  groups: "search:groups",
  available: "search:available",
  blocks: "search:blocks",
  candidates: "search:candidates",
  verified: "search:verifiedChecks",
  unknown: "search:unknownChecks",
  mismatch: "search:mismatchChecks",
  input_tokens: "search:inputTokens",
  output_tokens: "search:outputTokens",
} as const

const reasons = {
  cache_miss: "search:cacheMiss",
  provider_failure: "search:modelUnavailable",
  timeout: "search:modelTimeout",
  ungrounded: "search:modelUngrounded",
  invalid_output: "search:modelInvalid",
  abstain: "search:modelAbstain",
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
      {step.skipped === "confident" && <span>{t("search:modelReadSkipped")}</span>}
      {reason && <span>{t(reason)}</span>}
    </>
  )
}

const traceModes = {
  live: "search:modeLive",
  rules: "search:modeRules",
  cache_only: "search:modeCache",
} as const

function isStep(value: unknown): value is Record<string, unknown> & { name: string } {
  return (
    value !== null && typeof value === "object" && "name" in value && typeof value.name === "string"
  )
}

export function SearchTrace({
  trace,
}: {
  trace: components["schemas"]["DiagnosticSearchResponse"]["trace"]
}) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const format = useFormatters()
  const steps: unknown[] = Array.isArray(trace.steps) ? trace.steps : []
  const recorded = steps.filter(isStep)
  const occurrences = new Map<string, number>()
  const mode = traceModes[trace.model_mode as keyof typeof traceModes]
  const noTasks =
    (trace.model_mode === "live" || trace.model_mode === "cache_only") &&
    recorded.length > 0 &&
    recorded.every((step) => typeof step.model_calls !== "number")
  return (
    <div>
      <Button
        variant="secondary"
        size="compact"
        aria-haspopup="dialog"
        onClick={() => setOpen(true)}
      >
        {t("search:trace")}
      </Button>
      <Sheet
        open={open}
        onOpenChange={setOpen}
        title={t("search:trace")}
        closeLabel={t("search:closeTrace")}
      >
        {typeof trace.duration_ms === "number" && (
          <p>{t("search:traceTotal", { value: format.number(trace.duration_ms, 0) })}</p>
        )}
        {mode && <p className={styles.mode}>{t(mode)}</p>}
        {noTasks && <p>{t("search:tasksSkipped")}</p>}
        <ol className={styles.steps}>
          {recorded.map((step) => {
            const occurrence = (occurrences.get(step.name) ?? 0) + 1
            occurrences.set(step.name, occurrence)
            const key = titles[step.name as keyof typeof titles]
            const elapsed = step.task_ms ?? step.duration_ms
            return (
              <li className={styles.step} key={`${step.name}-${occurrence}`}>
                <strong>{t(key ?? "search:traceOther")}</strong>
                <div>
                  {typeof elapsed === "number" && (
                    <span>{t("search:duration", { value: format.number(elapsed, 2) })}</span>
                  )}
                  <StepSource step={step} />
                </div>
                {typeof step.normalized === "string" && <p lang="ru">{step.normalized}</p>}
                {Array.isArray(step.dropped) && step.dropped.length > 0 && (
                  <p>{t("search:modelDropped", { count: step.dropped.length })}</p>
                )}
                {Object.entries(counts).map(
                  ([field, label]) =>
                    typeof step[field] === "number" && (
                      <p key={field}>{t(label, { count: step[field] })}</p>
                    ),
                )}
              </li>
            )
          })}
        </ol>
        <p>{t("search:synthetic")}</p>
      </Sheet>
    </div>
  )
}
