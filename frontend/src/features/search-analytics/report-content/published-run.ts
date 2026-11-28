import type { EvaluationRun } from "@/entities/search-analytics"
import type { components } from "@/shared/api"

type StandMode = components["schemas"]["ModelStatus"]["mode"]

function newestFirst(runs: readonly EvaluationRun[]) {
  return [...runs].sort(
    (a, b) => Date.parse(b.completed_at) - Date.parse(a.completed_at) || b.run - a.run,
  )
}

export function latestRun(runs: readonly EvaluationRun[], stand?: StandMode) {
  const ordered = newestFirst(runs)
  const mode = stand === "rules" ? "rules" : "model"
  return (stand && ordered.find((run) => run.mode === mode)) || ordered[0]
}

export function comparesEngines(run: EvaluationRun) {
  return run.engines.some((entry) => entry.engine !== "smart")
}

export function comparisonRun(runs: readonly EvaluationRun[], current: EvaluationRun) {
  if (comparesEngines(current)) return undefined
  const candidates = newestFirst(runs).filter(comparesEngines)
  return candidates.find((run) => run.mode === current.mode) ?? candidates[0]
}

export const publishedEngines = ["smart", "store", "baseline"] as const
