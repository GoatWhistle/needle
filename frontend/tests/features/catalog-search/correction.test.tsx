import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import type { SearchResult } from "@/entities/catalog"
import { Results } from "@/features/catalog-search/results"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import ru from "@/shared/i18n/locales/ru/search.json"

it("shows the corrected words and a literal search link retaining the buyer profile", () => {
  const result = {
    query: "rfcgthcrbq",
    revision: 1,
    refinement_state: "unavailable",
    search_id: "result",
    session_id: "buyer",
    engine: "smart",
    ambiguous: false,
    first_category: null,
    category_vendor: null,
    corrected_query: { text: "Kaspersky", kind: "layout" },
    groups: [],
    blocks: [],
    intent: {
      normalized: "kaspersky",
      vendor: "kaspersky",
      family_id: null,
      category_id: null,
      confidence: 0.98,
      attributes: [],
    },
    trace: {},
    available_count: 0,
  } satisfies SearchResult
  render(
    <MemoryRouter initialEntries={["/search?q=rfcgthcrbq&profile=2"]}>
      <QueryClientProvider client={new QueryClient()}>
        <LocaleProvider instance={createI18n("ru")}>
          <Results result={result} />
        </LocaleProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  )
  expect(screen.getByRole("heading", { name: "rfcgthcrbq" })).toBeTruthy()
  expect(screen.getByText("Kaspersky")).toBeTruthy()
  expect(screen.getByText(ru.understood.layout)).toBeTruthy()
  const url = new URL(
    screen
      .getByRole("link", { name: ru.searchLiteral.replace("{{query}}", result.query) })
      .getAttribute("href") ?? "",
    "http://localhost",
  )
  expect(Object.fromEntries(url.searchParams)).toEqual({
    q: "rfcgthcrbq",
    profile: "2",
    literal: "1",
  })
})
