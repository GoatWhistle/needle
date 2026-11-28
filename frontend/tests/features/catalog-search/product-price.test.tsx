import { render, screen } from "@testing-library/react"
import { MemoryRouter } from "react-router"
import { expect, it } from "vitest"
import type { Product } from "@/entities/catalog"
import { ProductRow } from "@/features/catalog-search/product-row/product-row"
import { createI18n, LocaleProvider } from "@/shared/i18n"

const offer = {
  family_id: 1,
  name: "Editor",
  vendor: "Publisher",
  vendor_slug: "publisher",
  category_id: 1,
  category: "Software",
  product_type: "software",
  position_id: 23,
  position_name: "Editor Pro",
  attributes: {},
  constraint_checks: [],
  price_kopecks: 3500000,
  renewal_only: false,
  old_price_kopecks: 0,
  min_price_kopecks: 2000000,
  available: true,
  url: "https://store.softline.ru/editor",
  picture_url: null,
  variant_count: 2,
  verdict: "exact",
} satisfies Product

it("shows the family starting price alongside the selected offer price", () => {
  render(
    <MemoryRouter>
      <LocaleProvider instance={createI18n("en")}>
        <ProductRow product={offer} showVerdict onClick={() => {}} />
      </LocaleProvider>
    </MemoryRouter>,
  )
  expect(screen.getByText(/from .*20,000/i)).toBeTruthy()
  expect(screen.getByText(/35,000/)).toBeTruthy()
})

it("shows only the relevant offer facts and keeps the full offer name available", () => {
  const featured = {
    ...offer,
    position_name: "Editor Pro with a perpetual licence and digital delivery",
    attributes: {
      Edition: ["Pro"],
      Term: ["Perpetual"],
      "Licence type": ["Full"],
      "Delivery method": ["Digital"],
    },
    variant_count: 1,
  }
  render(
    <MemoryRouter>
      <LocaleProvider instance={createI18n("en")}>
        <ProductRow product={featured} showVerdict onClick={() => {}} matched={["Pro"]} />
      </LocaleProvider>
    </MemoryRouter>,
  )
  expect(screen.getByTitle(featured.position_name)).toBeTruthy()
  expect(screen.getByText(/matched.*pro/i)).toBeTruthy()
  expect(screen.getByText("Perpetual")).toBeTruthy()
  expect(screen.getByText("Full")).toBeTruthy()
  expect(screen.queryByText("Digital")).toBeNull()
  expect(screen.queryByRole("button")).toBeNull()
})
