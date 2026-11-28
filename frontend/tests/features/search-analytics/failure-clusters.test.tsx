import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { MemoryRouter } from "react-router"
import { beforeEach, expect, it, vi } from "vitest"
import type { SearchMetrics } from "@/entities/search-analytics"
import { FailureClusters } from "@/features/search-analytics/failure-clusters/failure-clusters"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import staff from "@/shared/i18n/locales/en/staff.json"

const analyse = vi.hoisted(() => vi.fn(async () => ({ checked: 3, created: 1 })))
vi.mock("@/entities/search-analytics", () => ({
  useClusterAnalysis: () => ({
    mutate: analyse,
    isPending: false,
    isError: false,
    isSuccess: false,
  }),
  useProposals: () => ({
    data: [{ id: 1, status: "pending", queries: ["linxu"] }],
  }),
}))
vi.mock("@/entities/search-analytics/analysis-attempts", () => ({
  useAnalysisAttempts: () => ({ data: [] }),
}))

beforeEach(() => analyse.mockClear())

const metrics = {
  searches: 2,
  failed: 2,
  failures_measured: 2,
  failures: [
    { search_id: "1", query: "linxu", available_count: 4, clicked: false, created_at: "" },
    { search_id: "2", query: "nothing", available_count: 0, clicked: false, created_at: "" },
  ],
  measurements: {
    clusters: [
      { key: "linxu", query: "linxu", count: 3, absent: false },
      { key: "nothing", query: "nothing", count: 1, absent: false },
    ],
  },
} as unknown as SearchMetrics

it("shows why each query failed and sends only the chosen rows with one action", async () => {
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <LocaleProvider instance={createI18n("en")}>
          <FailureClusters
            metrics={metrics}
            filters={{ days: 7, synthetic: true, engine: "smart" }}
          />
        </LocaleProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  )
  const row = within(screen.getByRole("row", { name: /linxu/ }))
  expect(row.getByText(staff.failures.reason.abandoned)).toBeTruthy()
  expect(row.getByText(staff.failures.status.pending)).toBeTruthy()
  expect(screen.getByText(staff.failures.reason.empty)).toBeTruthy()
  const action = screen.getByRole<HTMLButtonElement>("button", { name: staff.failures.review })
  expect(action.disabled).toBe(true)
  await userEvent.click(row.getByRole("checkbox"))
  await userEvent.click(action)
  expect(analyse).toHaveBeenCalledExactlyOnceWith(["linxu"])
})
