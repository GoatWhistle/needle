import type { Product } from "@/entities/catalog"
import { useOfferFacts } from "./use-offer-facts"

export interface RowFact {
  readonly kind: "term" | "licence" | "capacity"
  readonly value: string
}

export function useRowFacts(product: Product, matched: readonly string[]) {
  const facts = useOfferFacts(product.attributes, matched)
  const checks = product.constraint_checks ?? []
  const verified = checks.filter((check) => check.state === "verified" && check.evidence)
  const purchase = verified.find((check) => check.field === "purchase")?.evidence
  const capacity = verified.filter((check) => check.field !== "purchase")
  const term = facts.find((fact) => fact.group === "term")?.value
  const licence = purchase ?? facts.find((fact) => fact.group === "licence")?.value
  const chips: RowFact[] = [
    ...(term ? [{ kind: "term" as const, value: term }] : []),
    ...(licence ? [{ kind: "licence" as const, value: licence }] : []),
    ...capacity.map((check) => ({ kind: "capacity" as const, value: check.evidence ?? "" })),
  ].slice(0, 3)
  const fields = (state: "unknown" | "mismatch") => [
    ...new Set(checks.filter((check) => check.state === state).map((check) => check.field)),
  ]
  return {
    chips,
    purchase: verified.find((check) => check.field === "purchase")?.purchase,
    matched: facts.filter((fact) => fact.matched && fact.group === "edition").map((f) => f.value),
    unknown: fields("unknown"),
    mismatched: fields("mismatch"),
  }
}
