import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import type { EvaluationRun, SearchMetrics } from "@/entities/search-analytics"
import { FrozenResult } from "@/features/search-analytics/frozen-lead/frozen-lead"
import { TrafficMeasures } from "@/features/search-analytics/traffic-measures/traffic-measures"
import { createI18n, LocaleProvider } from "@/shared/i18n"

it("leads with the latest measured reference-first rates and their separate denominators", () => {
  const current: EvaluationRun = {
    run: 6,
    model: "rules",
    completed_at: "2026-11-26T12:00:00Z",
    engines: [
      ["smart", 53, 58],
      ["baseline", 24, 58],
      ["store", 41, 55],
    ].map(([engine, n, d]) => {
      const rate = { numerator: Number(n), denominator: Number(d) }
      return {
        engine: String(engine),
        observed: 64,
        reference_first: rate,
        precision_at_4: rate,
        four_available: rate,
        empty: rate,
      }
    }),
  }
  render(
    <MemoryRouter>
      <LocaleProvider instance={createI18n("en")}>
        <FrozenResult runs={[{ ...current, run: 4, engines: [] }, current]} />
      </LocaleProvider>
    </MemoryRouter>,
  )
  for (const amount of ["91.4%", "74.5%", "41.4%"]) expect(screen.getByText(amount)).toBeTruthy()
  expect(screen.getByText("41 of 55")).toBeTruthy()
  expect(screen.getByRole("link").getAttribute("href")).toContain("#staff-benchmarks")
})

it("uses comparable synthetic samples for the BM25 delta and preserves unmeasured cost", () => {
  const base: SearchMetrics = {
    searches: 10,
    empty: 1,
    shortfalls: 4,
    shortfalls_measured: 10,
    failures_measured: 10,
    failed: 2,
    reformulations: 0,
    abandoned_failures: 0,
    orders: 0,
    top_queries: [],
    failures: [],
    measurements: {
      p50_ms: 12,
      p95_ms: 19,
      latency_measured: 10,
      model_searches: 2,
      model_measured: 10,
      cost_per_thousand_rub: null,
      cost_measured: 8,
      absent_searches: 1,
      clusters: [],
    },
  }
  const instance = createI18n("en")
  const subject = (baseline: SearchMetrics) => (
    <LocaleProvider instance={instance}>
      <TrafficMeasures metrics={base} baseline={baseline} days={7} takenAt={0} />
    </LocaleProvider>
  )
  const rendered = render(subject({ ...base, failed: 5 }))
  expect(screen.getByText(/30.0 percentage points lower/)).toBeTruthy()
  expect(screen.getByText("No measurement")).toBeTruthy()
  rendered.rerender(subject({ ...base, searches: 12, failed: 5 }))
  expect(screen.queryByText(/percentage points/)).toBeNull()
})

it("leads with four headline numbers, each carrying its own sample", () => {
  render(
    <LocaleProvider instance={createI18n("en")}>
      <TrafficMeasures
        metrics={{
          searches: 72,
          empty: 11,
          shortfalls: 40,
          shortfalls_measured: 72,
          failures_measured: 72,
          failed: 19,
          reformulations: 0,
          abandoned_failures: 0,
          orders: 0,
          top_queries: [],
          failures: [],
          measurements: {
            p50_ms: 125,
            p95_ms: 443,
            latency_measured: 70,
            model_searches: 0,
            model_measured: 72,
            cost_per_thousand_rub: 0,
            cost_measured: 72,
            absent_searches: 4,
            clusters: [],
          },
        }}
        baseline={undefined}
        days={7}
        takenAt={Date.UTC(2026, 10, 28, 12)}
      />
    </LocaleProvider>,
  )
  expect(screen.getByText("26.4%")).toBeTruthy()
  expect(screen.getByText("443 ms")).toBeTruthy()
  expect(screen.getByText("Searches: 70. Days: 7. Taken: 28 November 2026")).toBeTruthy()
})
