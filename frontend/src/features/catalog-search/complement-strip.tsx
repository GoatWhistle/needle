import type { Product } from "@/entities/catalog"
import { ProductTile } from "@/entities/catalog/product-tile"
import { StoreLink } from "@/entities/catalog/store-link"
import { ScrollArea } from "@/shared/ui"
import styles from "./complement-strip.module.css"

export function ComplementStrip({
  label,
  products,
  onClick,
}: {
  readonly label: string
  readonly products: readonly Product[]
  readonly onClick: (id: number) => void
}) {
  return (
    <ScrollArea axis="inline" label={label} className={styles.viewport}>
      <ul className={styles.strip}>
        {products.map((product) => (
          <li key={product.family_id}>
            <ProductTile
              onOpen={() => onClick(product.family_id)}
              product={product}
              facts={
                product.position_name !== product.name && (
                  <span lang="ru">{product.position_name}</span>
                )
              }
            >
              <StoreLink url={product.url} onClick={() => onClick(product.family_id)} />
            </ProductTile>
          </li>
        ))}
      </ul>
    </ScrollArea>
  )
}
