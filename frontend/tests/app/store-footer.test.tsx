import { render, screen, within } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import { StoreFooter } from "@/app/store-footer/store-footer"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import common from "@/shared/i18n/locales/en/common.json"
import search from "@/shared/i18n/locales/ru/search.json"

it("links every category to a real catalogue search and every utility link to the supplier", () => {
  render(
    <MemoryRouter initialEntries={["/search?profile=2"]}>
      <LocaleProvider instance={createI18n("en")}>
        <StoreFooter />
      </LocaleProvider>
    </MemoryRouter>,
  )
  const categories = within(screen.getByRole("navigation", { name: common.footer.categories }))
  const targets = categories.getAllByRole("link").map((link) => {
    const url = new URL(link.getAttribute("href") ?? "", "http://localhost")
    expect(url.searchParams.get("profile")).toBe("2")
    return url.searchParams.get("q")
  })
  expect([...targets].sort()).toEqual(Object.values(search.categoryQueries).sort())
  const supplier = within(screen.getByRole("navigation", { name: "Softline Store" }))
  for (const link of supplier.getAllByRole("link"))
    expect(link.getAttribute("href")).toMatch(/^https:\/\/store\.softline\.ru\//)
})
