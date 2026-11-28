import type { ReactNode } from "react"
import type { Product } from "."
import { OfferPrice } from "./offer-price"
import { ProductCard } from "./product-card"

export function ProductTile({
  product,
  children,
  facts,
  onOpen,
}: {
  readonly product: Product
  readonly children?: ReactNode
  readonly facts?: ReactNode
  readonly onOpen?: () => void
}) {
  return (
    <ProductCard
      density="tile"
      name={product.name}
      vendor={product.vendor}
      pictureUrl={product.picture_url}
      destination={{ to: product.url, onOpen }}
      facts={facts}
      price={<OfferPrice product={product} size="compact" showFamilyStart={false} />}
      actions={children}
    />
  )
}
