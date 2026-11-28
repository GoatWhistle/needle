import type { Product } from "@/entities/catalog"
import { OfferPrice } from "@/entities/catalog/offer-price"
import { ProductCard } from "@/entities/catalog/product-card"
import { StoreLink } from "@/entities/catalog/store-link"
import { useTranslation } from "@/shared/i18n"
import { StatusBadge } from "@/shared/ui"
import styles from "./product-row.module.css"
import { ProductVariants } from "./product-variants"
import { RowFacts } from "./row-facts"
import { RowReason } from "./row-reason"
import { useRowFacts } from "./use-row-facts"

interface ProductRowProps {
  readonly product: Product
  readonly onClick: (id: number) => void
  readonly matched?: readonly string[]
  readonly analogOf?: string | undefined
  readonly showVerdict: boolean
  readonly compact?: boolean
}

export function ProductRow({
  product,
  onClick,
  matched = [],
  analogOf,
  showVerdict,
  compact = false,
}: ProductRowProps) {
  const { t } = useTranslation()
  const facts = useRowFacts(product, matched)
  const position = product.position_name?.trim()
  return (
    <ProductCard
      density="row"
      name={product.name}
      vendor={product.vendor}
      pictureUrl={product.picture_url}
      destination={{ to: product.url, onOpen: () => onClick(product.family_id) }}
      facts={
        <div className={styles.facts}>
          {position && position !== product.name && (
            <p className={styles.position} title={position} lang="ru">
              {position}
            </p>
          )}
          <div className={styles.line}>
            <RowReason
              product={product}
              analogOf={analogOf}
              matched={facts.matched}
              showVerdict={showVerdict}
            />
            {product.role === "requested" && (
              <StatusBadge>
                {t(product.renewal_only ? "search:renewalOnly" : "search:unavailableTerms")}
              </StatusBadge>
            )}
            {(product.in_stock ?? product.available) && product.role !== "requested" && (
              <span className={styles.stock}>{t("search:inStock")}</span>
            )}
            <RowFacts facts={facts} />
          </div>
        </div>
      }
      price={
        product.role !== "requested" && (
          <OfferPrice
            product={product}
            size={compact ? "compact" : "row"}
            showFamilyStart={false}
          />
        )
      }
      actions={
        <>
          <StoreLink url={product.url} onClick={() => onClick(product.family_id)} iconOnly />
          <ProductVariants product={product} onClick={onClick} />
        </>
      }
    />
  )
}
