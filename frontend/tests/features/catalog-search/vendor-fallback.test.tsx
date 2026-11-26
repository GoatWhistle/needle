import { render, screen } from "@testing-library/react"
import { expect, it } from "vitest"
import { GroupAvailability } from "@/features/catalog-search/group-availability"
import { createI18n, LocaleProvider } from "@/shared/i18n"

it("identifies ecosystem products when the exact product a buyer asked for is absent", () => {
  const group = {
    label: "results",
    products: [],
    shortfall: 0,
    category_id: null,
    vendor_fallback: { name: "1C", scope: "ecosystem" as const },
  }
  render(
    <LocaleProvider instance={createI18n("en")}>
      <GroupAvailability group={group} />
    </LocaleProvider>,
  )
  expect(screen.getByText(/No exact match.*1C ecosystem/)).toBeTruthy()
})
