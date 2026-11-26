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
  return useMutation({
    mutationFn: () =>
      unwrap(api.POST("/api/v1/analysis", { body: { synthetic, days, use_model: useModel } })),
    onSuccess: () => client.invalidateQueries({ queryKey: ["proposals", synthetic] }),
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
