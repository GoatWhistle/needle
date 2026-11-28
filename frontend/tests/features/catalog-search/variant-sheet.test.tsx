import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { render, screen, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeAll, expect, it, vi } from "vitest"
import { familyPositions } from "@/entities/catalog"
import { FamilyVariants } from "@/features/catalog-search/family-variants/family-variants"
import { createI18n, LocaleProvider } from "@/shared/i18n"

vi.mock("@/entities/catalog", () => ({ familyPositions: vi.fn() }))

beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute("open", "")
  }
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute("open")
  }
})

it("opens a sheet, appends the next twenty and expands offer details from its row", async () => {
  vi.mocked(familyPositions).mockImplementation(async (_id, _attribute, _value, limit, offset) => ({
    total: 23,
    facets: [{ name: "Edition", values: ["Standard"], counts: { Standard: 23 } }],
    common_prefix: "Product Enterprise",
    positions: Array.from({ length: Math.min(limit, 23 - offset) }, (_, i) => ({
      id: i + offset + 1,
      name: `Product Enterprise Offer ${i + offset + 1}`,
      price: 200 + i + offset,
      url: "https://example.com/offer",
      attributes: { Edition: "Standard" },
    })),
  }))
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LocaleProvider instance={createI18n("en")}>
        <FamilyVariants
          familyId={1}
          familyName="Product"
          count={23}
          from={200}
          onClick={() => {}}
        />
      </LocaleProvider>
    </QueryClientProvider>,
  )
  expect(familyPositions).not.toHaveBeenCalled()
  await userEvent.click(screen.getByRole("button", { name: /23/ }))
  const sheet = within(await screen.findByRole("dialog"))
  expect(await sheet.findByText("Product Enterprise")).toBeTruthy()
  expect(sheet.getAllByRole("listitem")).toHaveLength(20)
  await userEvent.click(sheet.getByRole("button", { name: /show more/i }))
  expect(await sheet.findByText("Offer 23")).toBeTruthy()
  expect(sheet.getAllByRole("listitem")).toHaveLength(23)
  expect(sheet.queryByRole("button", { name: /show more/i })).toBeNull()
  await userEvent.click(sheet.getByRole("button", { name: /Offer 1\b/ }))
  expect(sheet.getByText("Standard", { selector: "dd" })).toBeTruthy()
  expect(sheet.getByRole("link").getAttribute("href")).toBe("https://example.com/offer")
})
