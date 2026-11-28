import type { SearchResult } from "@/entities/catalog"

export type TraceStep = Record<string, unknown> & { readonly name: string }

function isStep(value: unknown): value is TraceStep {
  return (
    value !== null && typeof value === "object" && "name" in value && typeof value.name === "string"
  )
}

export function recordedSteps(trace: SearchResult["trace"]): TraceStep[] {
  const steps: unknown[] = Array.isArray(trace.steps) ? trace.steps : []
  return steps.filter(isStep)
}

export function stepNumber(steps: readonly TraceStep[], name: string, field: string) {
  const value = steps.find((step) => step.name === name)?.[field]
  return typeof value === "number" ? value : undefined
}

export function elapsedOf(steps: readonly TraceStep[], names: readonly string[]) {
  return steps
    .filter((step) => names.includes(step.name))
    .reduce((total, step) => {
      const value = step.task_ms ?? step.duration_ms
      return typeof value === "number" ? total + value : total
    }, 0)
}
