import { render, screen } from "@testing-library/react"
import { expect, it } from "vitest"
import type { EvaluationRun } from "@/entities/search-analytics"
import { comparisonRun, latestRun } from "@/features/search-analytics/report-content/published-run"
import { DailyTrend } from "@/features/search-analytics/search-activity/daily-trend"
import { createI18n, LocaleProvider } from "@/shared/i18n"

const share = { numerator: 1, denominator: 2 }
const engine = (name: string) => ({
  engine: name,
  observed: 64,
  reference_first: share,
  precision_at_4: share,
  four_available: share,
  empty: share,
})
const run = (
  id: number,
  day: string,
  mode: "rules" | "model",
  engines: string[],
): EvaluationRun => ({
  run: id,
  model: mode,
  mode,
  label: null,
  completed_at: `2026-11-${day}T12:00:00Z`,
  engines: engines.map(engine),
})

const runs = [
  run(8, "28", "rules", ["smart"]),
  run(6, "26", "model", ["smart", "baseline", "store"]),
  run(3, "25", "rules", ["smart", "baseline", "store"]),
]

it("pairs a smart-only run with the newest comparison of the same mode", () => {
  const current = latestRun(runs, "rules")
  expect(current?.run).toBe(8)
  expect(current && comparisonRun(runs, current)?.run).toBe(3)
})

it("adds no comparison when the shown run already measures the other engines", () => {
  const [, model] = runs
  expect(model && comparisonRun(runs, model)).toBeUndefined()
})

it("lists only active days while fewer than three days have searches", () => {
  const i18n = createI18n("en")
  render(
    <LocaleProvider instance={i18n}>
      <DailyTrend
        daily={[
          { day: "2026-11-25", searches: 0, failed: 0 },
          { day: "2026-11-26", searches: 72, failed: 19 },
          { day: "2026-11-27", searches: 0, failed: 0 },
        ]}
      />
    </LocaleProvider>,
  )
  expect(screen.getAllByRole("listitem")).toHaveLength(1)
  expect(screen.getByText(i18n.t("staff:trend.sparse", { count: 1 }))).toBeTruthy()
})
