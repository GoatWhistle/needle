import { useId } from "react"
import type { Product } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { OfferPrice } from "@/entities/catalog/offer-price"
import { StoreLink } from "@/entities/catalog/store-link"
import { useTranslation } from "@/shared/i18n"
import { Card, SectionHeader, StatusBadge } from "@/shared/ui"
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
  product: p,
  onClick,
  matched = [],
  analogOf,
  showVerdict,
  compact = false,
}: ProductRowProps) {
  const { t } = useTranslation()
  const heading = useId()
  const facts = useRowFacts(p, matched)
  const position = p.position_name?.trim()
  const inStock = p.in_stock ?? p.available
  return (
    <Card
      as="article"
      className={styles.row}
      aria-labelledby={heading}
      data-result-row
      data-compact={compact}
    >
      <div className={styles.thumb}>
        <CatalogCover url={p.picture_url} vendor={p.vendor} />
      </div>
      <div className={styles.identity}>
        <div className={styles.title}>
          <SectionHeader id={heading} as="h3" title={<span lang="ru">{p.name}</span>} />
          <span className={styles.vendor} lang="ru">
            {p.vendor}
          </span>
        </div>
        {position && position !== p.name && (
          <p className={styles.position} title={position} lang="ru">
            {position}
          </p>
        )}
        <div className={styles.line}>
          <RowReason
            product={p}
            analogOf={analogOf}
            matched={facts.matched}
            showVerdict={showVerdict}
          />
          {p.role === "requested" && (
            <StatusBadge>
              {t(p.renewal_only ? "search:renewalOnly" : "search:unavailableTerms")}
            </StatusBadge>
          )}
          <RowFacts facts={facts} />
        </div>
      </div>
      <div className={styles.price}>
        {p.role !== "requested" && <OfferPrice product={p} size={compact ? "compact" : "row"} />}
        {inStock && p.role !== "requested" && (
          <span className={styles.stock}>{t("search:inStock")}</span>
        )}
      </div>
      <div className={styles.actions}>
        <StoreLink url={p.url} onClick={() => onClick(p.family_id)} />
        <ProductVariants product={p} onClick={onClick} />
      </div>
    </Card>
  )
}
