import type { Product } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { OfferPrice } from "@/entities/catalog/offer-price"
import { ProductLink } from "@/entities/catalog/product-link"
import { Icon } from "@/shared/ui"
import styles from "./complement-strip.module.css"

export interface StripEvidence {
  readonly family_id: number
  readonly source_url: string
  readonly source_title: string
}

export function ComplementStrip({
  label,
  products,
  onClick,
  evidence = [],
}: {
  readonly label: string
  readonly products: readonly Product[]
  readonly onClick: (id: number) => void
  readonly evidence?: readonly StripEvidence[]
}) {
  return (
    <ul className={styles.strip} aria-label={label}>
      {products.map((product) => (
        <li key={product.family_id}>
          <span className={styles.cover}>
            <CatalogCover url={product.picture_url} vendor={product.vendor} />
          </span>
          <span className={styles.identity} lang="ru">
            <ProductLink
              destination={{ to: product.url, onOpen: () => onClick(product.family_id) }}
            >
              {product.name}
            </ProductLink>
            {product.position_name !== product.name && (
              <span className={styles.position} title={product.position_name ?? undefined}>
                {product.position_name}
              </span>
            )}
            {evidence
              .filter((item) => item.family_id === product.family_id)
              .map((item) => (
                <a
                  key={item.source_url}
                  className={styles.evidence}
                  href={item.source_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {item.source_title}
                  <Icon name="external-link" size="sm" />
                </a>
              ))}
          </span>
          <OfferPrice product={product} size="compact" showFamilyStart={false} />
        </li>
      ))}
    </ul>
  )
}
