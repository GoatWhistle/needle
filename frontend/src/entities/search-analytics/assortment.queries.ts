import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { api, type components, unwrap } from "@/shared/api"

export type FailureGroup = components["schemas"]["FailureGroupSchema"]
export type GapDecision = components["schemas"]["GapDecisionSchema"]
export type DecisionInput = components["schemas"]["DecisionInput"]
export type FamilyChoice = components["schemas"]["FamilyChoiceSchema"]

interface GroupScope {
  readonly group_key: string
  readonly synthetic: boolean
  readonly days: number
}

export function useFailureGroup(query: GroupScope) {
  return useQuery({
    queryKey: ["failure-group", query],
    queryFn: ({ signal }) =>
      unwrap(api.GET("/api/v1/failure-groups/detail", { params: { query }, signal })),
  })
}

export function useRecordGapDecision(query: GroupScope) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (body: DecisionInput) =>
      unwrap(api.POST("/api/v1/failure-groups/decision", { params: { query }, body })),
    onSuccess: () =>
      Promise.all([
        client.invalidateQueries({ queryKey: ["failure-group"] }),
        client.invalidateQueries({ queryKey: ["search-metrics"] }),
        client.invalidateQueries({ queryKey: ["proposals", query.synthetic] }),
      ]),
  })
}

export function useGapFamilies(q: string) {
  return useQuery({
    queryKey: ["gap-families", q],
    queryFn: ({ signal }) =>
      unwrap(api.GET("/api/v1/assortment-gaps/families", { params: { query: { q } }, signal })),
  })
}
