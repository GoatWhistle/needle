import type { EvaluationRun } from "@/entities/search-analytics"
import type { components } from "@/shared/api"

type StandMode = components["schemas"]["ModelStatus"]["mode"]

export function latestRun(runs: readonly EvaluationRun[], stand?: StandMode) {
  const ordered = [...runs].sort(
    (a, b) => Date.parse(b.completed_at) - Date.parse(a.completed_at) || b.run - a.run,
  )
  const mode = stand === "rules" ? "rules" : "model"
  return (stand && ordered.find((run) => run.mode === mode)) || ordered[0]
}

export const publishedEngines = ["smart", "store", "baseline"] as const
