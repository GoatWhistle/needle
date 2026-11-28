import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import { expect, it, vi } from "vitest"
import type { SearchResult } from "@/entities/catalog"
import { ComparisonSplit } from "@/features/search-comparison/comparison-split"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import search from "@/shared/i18n/locales/en/search.json"

vi.mock("@/entities/catalog", () => ({
  previewSearch: async () => ({ groups: [], corrected_query: null }),
}))

const result: SearchResult = {
  query: "rfcgthcrbq",
  corrected_query: { text: "kaspersky", kind: "layout" },
  revision: 1,
  refinement_state: "unavailable",
  search_id: "search",
  session_id: "buyer",
  engine: "smart",
  ambiguous: false,
  first_category: null,
  category_vendor: null,
  intent: {
    normalized: "kaspersky",
    vendor: null,
    family_id: null,
    category_id: null,
    attributes: [],
    confidence: 1,
    constraints: { purchase: [], capacity: [] },
  },
  trace: {},
  available_count: 0,
  groups: [],
  blocks: [],
}

it("shows both engines with the comparison method", async () => {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LocaleProvider instance={createI18n("en")}>
        <ComparisonSplit result={result} customerId={null} />
      </LocaleProvider>
    </QueryClientProvider>,
  )
  expect(await screen.findByRole("heading", { name: search.split.smart })).toBeTruthy()
  expect(screen.getByRole("heading", { name: search.split.baseline })).toBeTruthy()
  expect(screen.getByText(search.split.method)).toBeTruthy()
})
