import type { SearchResult } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure } from "@/shared/ui"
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
} as const
const counts = {
  lexical: "search:lexical",
  semantic: "search:semantic",
  fused: "search:fused",
  groups: "search:groups",
  available: "search:available",
  blocks: "search:blocks",
  candidates: "search:candidates",
  input_tokens: "search:inputTokens",
  output_tokens: "search:outputTokens",
} as const

function StepSource({ step }: { step: Record<string, unknown> }) {
  const { t } = useTranslation()
  return (
    <>
      {step.source === "rules" && <span>{t("search:rules")}</span>}
      {step.source === "model" && <span>{t("search:model")}</span>}
      {typeof step.model === "string" && <span>{step.model}</span>}
      {step.cached === true && <span>{t("search:cacheHit")}</span>}
      {step.reason === "cache_miss" && <span>{t("search:cacheMiss")}</span>}
      {step.reason === "provider_failure" && <span>{t("search:modelUnavailable")}</span>}
      {step.reason === "ungrounded" && <span>{t("search:modelUngrounded")}</span>}
    </>
  )
}

function isStep(value: unknown): value is Record<string, unknown> & { name: string } {
  return (
    value !== null && typeof value === "object" && "name" in value && typeof value.name === "string"
  )
}

export function SearchTrace({ trace }: { trace: SearchResult["trace"] }) {
  const { t } = useTranslation()
  const format = useFormatters()
  const steps: unknown[] = Array.isArray(trace.steps) ? trace.steps : []
  return (
    <Disclosure label={t("search:trace")}>
      <ol className={styles.steps}>
        {steps.filter(isStep).map((step) => {
          const key = titles[step.name as keyof typeof titles]
          return (
            <li key={step.name}>
              <strong>{key ? t(key) : step.name}</strong>
              <div>
                {typeof step.duration_ms === "number" && (
                  <span>{t("search:duration", { value: format.number(step.duration_ms, 2) })}</span>
                )}
                <StepSource step={step} />
              </div>
              {typeof step.normalized === "string" && <p lang="ru">{step.normalized}</p>}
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
    </Disclosure>
  )
}
