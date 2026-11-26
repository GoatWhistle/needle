import { useQuery } from "@tanstack/react-query"
import { api, unwrap } from "@/shared/api"

export function useAnalysisAttempts(synthetic: boolean) {
  return useQuery({
    queryKey: ["proposals", synthetic, "attempts"],
    queryFn: ({ signal }) =>
      unwrap(
        api.GET("/api/v1/analysis/attempts", {
          params: { query: { synthetic } },
          signal,
        }),
      ),
  })
}
