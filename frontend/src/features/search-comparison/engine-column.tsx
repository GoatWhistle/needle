import { useId } from "react"
import type { SearchResult } from "@/entities/catalog"
import { ProductTile } from "@/entities/catalog/product-tile"
import { useTranslation } from "@/shared/i18n"
import { staggerStyle } from "@/shared/motion"
import { SectionHeader } from "@/shared/ui"
import styles from "./comparison-split.module.css"

const shown = 8

export function EngineColumn({
  title,
  result,
}: {
  readonly title: string
  readonly result: SearchResult
}) {
  const { t } = useTranslation()
  const heading = useId()
  const products = result.groups.flatMap((group) => group.products).slice(0, shown)
  return (
    <section className={styles.column} aria-labelledby={heading}>
      <SectionHeader
        id={heading}
        as="h3"
        title={title}
        description={t("search:split.count", { count: products.length })}
      />
      {result.corrected_query && (
        <p className={styles.corrected}>
          {t("search:split.corrected", { query: result.corrected_query.text })}
        </p>
      )}
      {products.length > 0 ? (
        <ol className={styles.list}>
          {products.map((product, index) => (
            <li key={product.family_id} style={staggerStyle(Math.min(index, 3))}>
              <ProductTile product={product} />
            </li>
          ))}
        </ol>
      ) : (
        <p>{t("search:empty")}</p>
      )}
    </section>
  )
}
