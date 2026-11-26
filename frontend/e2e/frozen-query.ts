import { readFileSync } from "node:fs"

export function frozenQuery(id: string): string {
  const file = new URL("../../backend/benchmarks/eval-set-v1.json", import.meta.url)
  const { cases }: { cases: { id: string; query: string }[] } = JSON.parse(
    readFileSync(file, "utf8"),
  )
  const entry = cases.find((current) => current.id === id)
  if (!entry) throw new Error(`Evaluation case missing: ${id}`)
  return entry.query
}
