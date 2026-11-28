import type { Proposal } from "@/entities/search-analytics"

export function verdictOf(evidence: Proposal["evidence"]) {
  const regressions = Array.isArray(evidence.regressions) ? evidence.regressions.length : 0
  if (regressions > 0) return { kind: "regressions" as const, count: regressions }
  const cluster = evidence.cluster
  const gained = cluster ? cluster.after - cluster.before : 0
  if (gained > 0) return { kind: "gain" as const, count: gained }
  return { kind: "same" as const, count: 0 }
}
