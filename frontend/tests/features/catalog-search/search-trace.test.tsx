import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { expect, it } from "vitest"
import { SearchTrace } from "@/features/catalog-search/search-trace"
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
      <SearchTrace trace={{ model_mode: "live", steps }} />
    </LocaleProvider>,
  )
  await userEvent.click(screen.getByRole("button", { name: en.trace }))
  for (const label of [en.modeLive, en.rules, en.modelAttempt, en.modelTimeout, en.cacheHit]) {
    expect(screen.getByText(label)).toBeTruthy()
  }
  expect(screen.queryByText(en.modelLive)).toBeNull()
  expect(screen.queryByText(en.tasksSkipped)).toBeNull()
})
