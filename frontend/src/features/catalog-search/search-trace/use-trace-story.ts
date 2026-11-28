import type { SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import { platformName } from "../platform-name"
import { elapsedOf, recordedSteps, stepNumber } from "./trace-steps"

const segments = {
  smb: "search:segmentSmb",
  corporate: "search:segmentCorporate",
  government: "search:segmentGovernment",
  individual: "search:segmentIndividual",
} as const

export interface TraceStage {
  readonly key: "read" | "found" | "checked" | "profile" | "shown"
  readonly title: string
  readonly details: readonly string[]
  readonly elapsed: number
}

function useReading(result: SearchResult): string[] {
  const { t } = useTranslation()
  const correction = result.corrected_query?.text
  const category = result.groups?.flatMap((group) => group.products)[0]?.category
  const platform = result.intent.platform
  const conditions = (result.intent.constraints?.capacity ?? []).map(({ minimum, unit }) =>
    t(`search:capacity.${unit}`, { count: minimum }),
  )
  if (platform) {
    conditions.push(t("search:understood.platform", { platform: platformName(platform) }))
  }
  return [
    correction
      ? t("search:story.corrected", { from: result.query, to: correction })
      : t("search:story.asWritten", { query: result.query }),
    ...conditions.map((condition) => t("search:story.condition", { condition })),
    ...(category ? [t("search:story.category", { category })] : []),
  ]
}

export function useTraceStory(result: SearchResult): TraceStage[] {
  const { t } = useTranslation()
  const reading = useReading(result)
  const steps = recordedSteps(result.trace)
  const stages: TraceStage[] = []
  function add(key: TraceStage["key"], title: string, details: string[], names: string[]) {
    stages.push({ key, title, details, elapsed: elapsedOf(steps, names) })
  }
  add("read", t("search:story.read"), reading, ["intent", "intent_refinement", "category_scope"])

  const fused = stepNumber(steps, "hybrid_retrieval", "fused")
  const lexical = stepNumber(steps, "hybrid_retrieval", "lexical")
  const semantic = stepNumber(steps, "hybrid_retrieval", "semantic")
  if (fused !== undefined) {
    const sources =
      lexical === undefined || semantic === undefined
        ? []
        : [t("search:story.sources", { lexical, semantic })]
    add("found", t("search:story.found", { count: fused }), sources, ["hybrid_retrieval"])
  }

  const candidates = stepNumber(steps, "license_verification", "candidates")
  if (candidates !== undefined) {
    const names = ["ranking", "candidate_judge", "license_verification"]
    const title = t("search:story.checked", { count: candidates })
    add("checked", title, [t("search:story.checks")], names)
  }

  const buyer = steps.find((step) => step.name === "buyer_context")
  const segment = segments[buyer?.segment as keyof typeof segments]
  if (buyer && segment && typeof buyer.customer_id === "number") {
    const effect = t(buyer.applied ? "search:story.applied" : "search:story.unchanged")
    add("profile", t("search:story.profile"), [t(segment), effect], ["buyer_context"])
  }

  const available = stepNumber(steps, "assembly", "available") ?? result.available_count
  const blocks = stepNumber(steps, "assembly", "blocks") ?? 0
  const extra = blocks > 0 ? [t("search:story.blocks", { count: blocks })] : []
  add("shown", t("search:story.shown", { count: available }), extra, ["assembly"])
  return stages
}
