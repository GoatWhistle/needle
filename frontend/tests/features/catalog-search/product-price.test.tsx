import { render, screen } from "@testing-library/react"
import { expect, it } from "vitest"
import type { Product } from "@/entities/catalog"
import { ProductRow } from "@/features/catalog-search/product-row"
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
  price_kopecks: 3500000,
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
    <LocaleProvider instance={createI18n("en")}>
      <ProductRow product={offer} showVerdict onClick={() => {}} />
    </LocaleProvider>,
  )
  expect(screen.getByText(/from .*20,000/i)).toBeTruthy()
  expect(screen.getByText(/35,000/)).toBeTruthy()
})
