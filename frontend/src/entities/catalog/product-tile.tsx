import { type ReactNode, useId } from "react"
import { Card, SectionHeader } from "@/shared/ui"
import type { Product } from "."
import { CatalogCover } from "./catalog-cover"
import { OfferPrice } from "./offer-price"
import styles from "./product-tile.module.css"

export function ProductTile({
  product,
  children,
}: {
  readonly product: Product
  readonly children?: ReactNode
}) {
  const heading = useId()
  return (
    <Card as="article" className={styles.tile} aria-labelledby={heading}>
      <div className={styles.thumb}>
        <CatalogCover url={product.picture_url} vendor={product.vendor} />
      </div>
      <div className={styles.copy}>
        <span className={styles.vendor} lang="ru">
          {product.vendor}
        </span>
        <SectionHeader id={heading} as="h3" title={<span lang="ru">{product.name}</span>} />
        <OfferPrice product={product} size="compact" />
        {children}
      </div>
    </Card>
  )
}
