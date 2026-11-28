import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import type { Product, SearchResult } from "@/entities/catalog"
import { Results } from "@/features/catalog-search/results"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import ru from "@/shared/i18n/locales/ru/search.json"

function product(id: number, name: string, extra: Partial<Product> = {}): Product {
  return {
    family_id: id,
    name,
    vendor: "Vendor",
    vendor_slug: "vendor",
    category_id: 1,
    category: "Antivirus",
    product_type: "software",
    position_id: id,
    position_name: `${name} licence`,
    attributes: {},
    constraint_checks: [],
    price_kopecks: 10000,
    old_price_kopecks: 0,
    available: true,
    url: "https://store.softline.ru/item",
    picture_url: null,
    variant_count: 1,
    verdict: "exact",
    role: "exact",
    ...extra,
  }
}

const unsure = product(2, "Unsure Shield", {
  role: null,
  verdict: "unverified",
  constraint_checks: [
    { field: "purchase", state: "unknown" },
    { field: "device", state: "unknown" },
  ],
})

const result: SearchResult = {
  query: "antivirus",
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
    normalized: "antivirus",
    vendor: null,
    family_id: null,
    category_id: 1,
    attributes: [],
    confidence: 1,
    constraints: {
      purchase: [{ mode: "new", source: null }],
      capacity: [{ minimum: 50, unit: "device", source: "for 50" }],
    },
  },
  trace: {},
  available_count: 1,
  groups: [
    { label: "results", category_id: 1, shortfall: 3, products: [product(1, "Sure Shield")] },
  ],
  blocks: [{ kind: "unverified", reason: "", products: [unsure], evidence: [] }],
}

function view() {
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <LocaleProvider instance={createI18n("ru")}>
          <Results result={result} />
        </LocaleProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  )
}

it("states how the query was read in shopper words", () => {
  view()
  expect(screen.getByText(ru.understood.label)).toBeTruthy()
  expect(screen.getByText(ru.capacity.device_many.replace("{{count}}", "50"))).toBeTruthy()
  expect(screen.queryByText(ru.purchaseModes.new)).toBeNull()
  expect(screen.getByText(new RegExp(ru.found.similarBelow))).toBeTruthy()
})

it("opens clarification when exact matches are fewer than four", async () => {
  view()
  expect(screen.getByText("Unsure Shield")).toBeTruthy()
  expect(screen.getByText(new RegExp(ru.clarification.listedPrice))).toBeTruthy()
  await userEvent.click(
    screen.getByRole("button", {
      name: ru.unverifiedCount.replace("{{count, number}}", "1"),
    }),
  )
  expect(screen.queryByText("Unsure Shield")).toBeNull()
})
