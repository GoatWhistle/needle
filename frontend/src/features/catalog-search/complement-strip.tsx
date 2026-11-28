import type { Product } from "@/entities/catalog"
import { ProductTile } from "@/entities/catalog/product-tile"
import { StoreLink } from "@/entities/catalog/store-link"
import { Icon, ScrollArea } from "@/shared/ui"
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
    <ScrollArea axis="inline" label={label} className={styles.viewport}>
      <ul className={styles.strip}>
        {products.map((product) => (
          <li key={product.family_id}>
            <ProductTile
              onOpen={() => onClick(product.family_id)}
              product={product}
              facts={
                <>
                  {product.position_name !== product.name && (
                    <span lang="ru">{product.position_name}</span>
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
                        lang="ru"
                      >
                        {item.source_title}
                        <Icon name="external-link" size="sm" />
                      </a>
                    ))}
                </>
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
