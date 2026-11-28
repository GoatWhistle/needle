import type { Product } from "@/entities/catalog"
import { staggerStyle } from "@/shared/motion"
import { ProductRow } from "./product-row/product-row"
import styles from "./results.module.css"

export function OfferList({
  products,
  matched = [],
  analogOf,
  onClick,
  showVerdict = false,
  compact = false,
  fillIds = [],
}: {
  readonly products: readonly Product[]
  readonly matched?: readonly string[]
  readonly analogOf?: string | undefined
  readonly onClick: (id: number) => void
  readonly showVerdict?: boolean
  readonly compact?: boolean
  readonly fillIds?: readonly unknown[]
}) {
  if (!products.length) return null
  return (
    <ul className={styles.list}>
      {products.map((product, index) => (
        <li key={product.family_id} style={staggerStyle(Math.min(index, 3))}>
          <ProductRow
            product={product}
            onClick={onClick}
            matched={matched}
            analogOf={analogOf}
            showVerdict={showVerdict}
            compact={compact}
            ruleFill={fillIds.includes(product.family_id)}
          />
        </li>
      ))}
    </ul>
  )
}
