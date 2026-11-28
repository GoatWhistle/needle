import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { MemoryRouter } from "react-router"
import { afterEach, expect, it } from "vitest"
import { StoreMenu } from "@/app/app-header/store-menu"
import { setDemoLayer, useDemoRequest } from "@/shared/demo-layer"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import common from "@/shared/i18n/locales/en/common.json"
import search from "@/shared/i18n/locales/en/search.json"
import { ThemeProvider } from "@/shared/theme"

afterEach(() => {
  setDemoLayer(false)
})

function Probe({ requested = null }: { requested?: string | null }) {
  useDemoRequest(requested)
  return <StoreMenu catalog="/search?view=catalog" demo />
}

function view(requested: string | null = null) {
  return render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <LocaleProvider instance={createI18n("en")}>
          <ThemeProvider>
            <Probe requested={requested} />
          </ThemeProvider>
        </LocaleProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  )
}

it("shows only the buyer profile when the demo layer is on", async () => {
  view()
  await userEvent.click(screen.getByRole("button", { name: common.demo.control }))
  expect(screen.queryByText(search.profileLabel)).toBeNull()
  await userEvent.click(screen.getByRole("switch", { name: common.demo.label }))
  expect(screen.getAllByRole("switch")).toHaveLength(1)
  expect(screen.getByText(search.profileLabel)).toBeTruthy()
  expect(localStorage.getItem("needle.demo-layer")).toBe("true")
})

it("turns the demo layer on from the address and remembers it", async () => {
  view("1")
  await userEvent.click(screen.getByRole("button", { name: common.demo.control }))
  expect(screen.getByRole<HTMLInputElement>("switch", { name: common.demo.label }).checked).toBe(
    true,
  )
})
