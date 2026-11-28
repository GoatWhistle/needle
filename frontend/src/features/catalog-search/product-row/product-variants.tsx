import type { Product } from "@/entities/catalog"
import { FamilyVariants } from "../family-variants/family-variants"
import styles from "./product-row.module.css"

export function ProductVariants({
  product,
  onClick,
}: {
  readonly product: Product
  readonly onClick: (id: number) => void
}) {
  if (product.variant_count < 2) return null
  return (
    <div className={styles.variants}>
      <FamilyVariants
        familyId={product.family_id}
        familyName={product.name}
        count={product.variant_count}
        onClick={onClick}
      />
    </div>
  )
}
