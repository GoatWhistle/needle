import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { expect, it, vi } from "vitest"
import { ComparisonSplit } from "@/features/search-comparison/comparison-split"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import search from "@/shared/i18n/locales/en/search.json"

vi.mock("@/entities/catalog", () => ({
  compareSearch: async () => ({
    smart: { groups: [], corrected_query: { text: "kaspersky", kind: "layout" } },
    baseline: { groups: [], corrected_query: null },
  }),
}))

it("switches between engines with tabs on a narrow screen", async () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LocaleProvider instance={createI18n("en")}>
        <ComparisonSplit query="rfcgthcrbq" customerId={null} />
      </LocaleProvider>
    </QueryClientProvider>,
  )
  expect(await screen.findByRole("heading", { name: search.split.smart })).toBeTruthy()
  expect(screen.queryByRole("heading", { name: search.split.baseline })).toBeNull()
  await userEvent.click(screen.getByRole("radio", { name: search.split.baseline }))
  expect(screen.getByRole("heading", { name: search.split.baseline })).toBeTruthy()
  expect(screen.queryByRole("heading", { name: search.split.smart })).toBeNull()
  expect(screen.getByText(search.split.method)).toBeTruthy()
})
