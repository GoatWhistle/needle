import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import type { Product, SearchResult } from "@/entities/catalog"
import { Results } from "@/features/catalog-search/results"
import { createI18n, LocaleProvider } from "@/shared/i18n"

function card(id: number, name: string, available: boolean): Product {
  return {
    family_id: id,
    name,
    available,
    category_id: 1,
    category: "CAD",
    product_type: "software",
    vendor: "Publisher",
    vendor_slug: "publisher",
    position_id: id,
    position_name: name,
    attributes: {},
    constraint_checks: [],
    price_kopecks: available ? 10000 : 0,
    old_price_kopecks: 0,
    url: "",
    picture_url: null,
    variant_count: 1,
    verdict: available ? "substitute" : "exact",
    role: available ? "replacement" : "requested",
  }
}

it("identifies the unavailable product and lists its available replacements", () => {
  const result = {
    query: "autocad",
    corrected_query: null,
    revision: 1,
    refinement_state: "unavailable",
    search_id: "search",
    session_id: "buyer",
    engine: "smart",
    ambiguous: false,
    first_category: null,
    category_vendor: null,
    intent: {
      normalized: "autocad",
      vendor: "autodesk",
      family_id: 1,
      category_id: 1,
      confidence: 1,
      attributes: [],
    },
    trace: {},
    available_count: 1,
    blocks: [],
    groups: [
      {
        label: "results",
        category_id: 1,
        shortfall: 3,
        products: [card(1, "AutoCAD", false), card(2, "nanoCAD", true)],
      },
    ],
  } satisfies SearchResult
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <LocaleProvider instance={createI18n("en")}>
          <Results result={result} />
        </LocaleProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  )
  expect(screen.getByText("Found 1 alternative.")).toBeTruthy()
  expect(screen.getByText(/AutoCAD is currently unavailable.*nanoCAD/)).toBeTruthy()
})
