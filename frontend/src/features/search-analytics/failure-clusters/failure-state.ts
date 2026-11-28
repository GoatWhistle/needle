import type { Proposal, SearchMetrics } from "@/entities/search-analytics"

type Cluster = SearchMetrics["measurements"]["clusters"][number]

export type FailureReason = "absent" | "empty" | "abandoned" | "unmatched" | "unrecorded"
export type FailureStatus = "pending" | "accepted" | "rejected" | "checked" | "open" | "unknown"

export function failureReason(
  cluster: Cluster,
  failures: SearchMetrics["failures"],
): FailureReason {
  if (cluster.absent) return "absent"
  const seen = failures.filter((failure) => failure.query === cluster.query)
  if (!seen.length) return "unrecorded"
  if (seen.every((failure) => failure.available_count === 0)) return "empty"
  return seen.some((failure) => !failure.clicked) ? "abandoned" : "unmatched"
}

export function failureStatus(
  query: string,
  proposals: readonly Proposal[] | undefined,
  attempts: readonly Record<string, unknown>[] | undefined,
): FailureStatus {
  const proposal = proposals?.find((item) => item.queries.includes(query))
  if (proposal?.status === "accepted" || proposal?.status === "rejected") return proposal.status
  if (proposal) return "pending"
  if (!proposals || !attempts) return "unknown"
  return attempts.some((step) => step.query === query) ? "checked" : "open"
}
