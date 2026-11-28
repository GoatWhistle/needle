import type { Product } from "@/entities/catalog"
import { FamilyVariants } from "../family-variants/family-variants"

export function ProductVariants({
  product,
  onClick,
}: {
  readonly product: Product
  readonly onClick: (id: number) => void
}) {
  if (product.variant_count < 2) return null
  return (
    <FamilyVariants
      familyId={product.family_id}
      familyName={product.name}
      count={product.variant_count}
      from={product.role === "requested" ? null : (product.min_price_kopecks ?? null)}
      onClick={onClick}
    />
  )
}
