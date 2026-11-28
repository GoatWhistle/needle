import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { api, type components, unwrap } from "@/shared/api"

import { useModelPreference } from "@/shared/model-preference"

export type Proposal = components["schemas"]["ProposalResponse"]
type Decision = components["schemas"]["ReviewInput"]["decision"]

export function useProposals(synthetic: boolean) {
  return useQuery({
    queryKey: ["proposals", synthetic],
    queryFn: ({ signal }) =>
      unwrap(api.GET("/api/v1/proposals", { params: { query: { synthetic } }, signal })),
  })
}

export function useAnalysis(synthetic: boolean, days: number) {
  const useModel = useModelPreference()
  const client = useQueryClient()
  const mutation = useMutation({
    mutationFn: (clusterKey: string | undefined) =>
      unwrap(
        api.POST("/api/v1/analysis", {
          body: {
            synthetic,
            days,
            use_model: useModel,
            ...(clusterKey ? { cluster_key: clusterKey } : {}),
          },
        }),
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: ["proposals", synthetic] }),
  })
  return { ...mutation, mutate: (clusterKey?: string) => mutation.mutate(clusterKey) }
}

export function useClusterAnalysis(synthetic: boolean, days: number) {
  const useModel = useModelPreference()
  const client = useQueryClient()
  return useMutation({
    mutationFn: async (keys: readonly string[]) => {
      const total = { checked: 0, created: 0 }
      for (const key of keys) {
        const outcome = await unwrap(
          api.POST("/api/v1/analysis", {
            body: { synthetic, days, use_model: useModel, cluster_key: key },
          }),
        )
        total.checked += outcome.checked
        total.created += outcome.created
      }
      return total
    },
    onSettled: () => client.invalidateQueries({ queryKey: ["proposals", synthetic] }),
  })
}

export function useReviewProposal() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: Decision }) =>
      unwrap(
        api.POST("/api/v1/proposals/{proposal_id}/review", {
          params: { path: { proposal_id: id } },
          body: { decision },
        }),
      ),
    onSettled: () => client.invalidateQueries({ queryKey: ["proposals"] }),
  })
}
