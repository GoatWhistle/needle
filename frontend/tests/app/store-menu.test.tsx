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
  return <StoreMenu catalog="/search?view=catalog" />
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

it.each([null, "1"])(
  "keeps the shopper menu free of diagnostics for demo request %s",
  async (value) => {
    view(value)
    await userEvent.click(screen.getByRole("button", { name: common.shell.menu }))
    expect(screen.queryByRole("combobox", { name: search.profileLabel })).toBeNull()
    expect(screen.queryByRole("switch", { name: common.demo.label })).toBeNull()
  },
)
