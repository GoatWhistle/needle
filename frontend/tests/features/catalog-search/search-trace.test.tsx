import { render, screen } from "@testing-library/react"
import { expect, it } from "vitest"
import type { SearchResult } from "@/entities/catalog"
import { SearchTrace } from "@/features/catalog-search/search-trace/search-trace"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import en from "@/shared/i18n/locales/en/search.json"

it("separates the applied decision from live attempts, cached answers and timeouts", async () => {
  const steps = [
    {
      name: "intent_refinement",
      source: "rules",
      model_calls: 1,
      cached: false,
      reason: "timeout",
    },
    { name: "candidate_judge", source: "model", model_calls: 0, cached: true, reason: "accepted" },
  ]
  render(
    <LocaleProvider instance={createI18n("en")}>
      <SearchTrace
        result={
          {
            query: "editor",
            groups: [],
            intent: {},
            available_count: 0,
            trace: { model_mode: "live", steps },
          } as unknown as SearchResult
        }
      />
    </LocaleProvider>,
  )
  expect(screen.getByRole("region", { name: en.trace })).toBeTruthy()
  for (const label of [en.modeLive, en.rules, en.modelAttempt, en.modelTimeout, en.cacheHit]) {
    expect(screen.getByText(label)).toBeTruthy()
  }
  expect(screen.queryByText(en.modelLive)).toBeNull()
  expect(screen.queryByText(en.tasksSkipped)).toBeNull()
})
