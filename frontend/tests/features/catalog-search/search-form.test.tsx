import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { useState } from "react"
import { beforeEach, expect, it, vi } from "vitest"
import { SearchForm } from "@/features/catalog-search/search-form"
import { ApiError } from "@/shared/api"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import copy from "@/shared/i18n/locales/en/search.json"

const suggest = vi.hoisted(() => vi.fn())
vi.mock("@/entities/catalog", () => ({ suggest }))

beforeEach(() => {
  suggest.mockReset()
  document.documentElement.style.setProperty("--delay-debounce", "160ms")
})

function Probe() {
  const [value, setValue] = useState("")
  return (
    <SearchForm
      value={value}
      onChange={setValue}
      onSearch={() => {}}
      pending={false}
      placeholder={value}
    />
  )
}

function view() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LocaleProvider instance={createI18n("en")}>
        <Probe />
      </LocaleProvider>
    </QueryClientProvider>,
  )
}

it("says that nothing is suggested for a long phrase instead of staying silent", async () => {
  suggest.mockResolvedValue([])
  view()
  await userEvent.type(screen.getByRole("combobox"), "antivirus for 50")
  expect(await screen.findByText(copy.suggestEmpty)).toBeTruthy()
  expect(screen.getByRole("combobox").getAttribute("aria-expanded")).toBe("false")
  expect(suggest.mock.calls.length).toBeLessThan(5)
})

it("opens suggestions with the supplier price while the buyer types", async () => {
  suggest.mockResolvedValue([
    { family_id: 7, name: "AnyDesk", vendor: "AnyDesk", price_kopecks: 0, picture_url: null },
  ])
  view()
  await userEvent.type(screen.getByRole("combobox"), "any")
  const option = await screen.findByRole("option", { name: /AnyDesk/ })
  expect(option.textContent).toContain(copy.quote)
})

it("offers a retry inside the panel when suggestions fail", async () => {
  suggest.mockImplementation(async () => {
    throw new ApiError(503, "server_unavailable")
  })
  view()
  await userEvent.type(screen.getByRole("combobox"), "any")
  expect(await screen.findByText(copy.suggestError)).toBeTruthy()
})
