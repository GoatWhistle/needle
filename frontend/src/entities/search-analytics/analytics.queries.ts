import { useQuery } from "@tanstack/react-query"
import { api, type components, type paths, unwrap } from "@/shared/api"

const metricsPath = "/api/v1/metrics"
const ACTIVITY_REFRESH_MS = 30_000
const evaluationPath = "/api/v1/evaluation/runs"

export type MetricsFilters = Required<
  NonNullable<paths[typeof metricsPath]["get"]["parameters"]["query"]>
>

export type SearchMetrics = components["schemas"]["MetricsResponse"]
export type EvaluationRun = components["schemas"]["EvaluationRun"]
export type EngineMeasurement = components["schemas"]["EngineMeasurement"]
export type MeasuredShare = components["schemas"]["MeasuredShare"]

export function useSearchMetrics(filters: MetricsFilters, enabled = true, live = false) {
  return useQuery({
    enabled,
    refetchInterval: live ? ACTIVITY_REFRESH_MS : false,
    queryKey: ["search-metrics", filters],
    queryFn: ({ signal }) => unwrap(api.GET(metricsPath, { params: { query: filters }, signal })),
  })
}

export function useEvaluationRuns() {
  return useQuery({
    queryKey: ["evaluation-runs"],
    queryFn: ({ signal }) => unwrap(api.GET(evaluationPath, { signal })),
  })
}

export function useStandMode() {
  return useQuery({
    queryKey: ["stand-mode"],
    queryFn: ({ signal }) => unwrap(api.GET("/api/v1/model-status", { signal })),
    select: (status) => status.mode,
  })
}
