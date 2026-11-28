import { useId } from "react"
import type { SearchResult } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { ProductLink } from "@/entities/catalog/product-link"
import { useTranslation } from "@/shared/i18n"
import { staggerStyle } from "@/shared/motion"
import { SectionHeader } from "@/shared/ui"
import styles from "./comparison-split.module.css"

export function EngineColumn({
  title,
  result,
  includeClarifications = false,
}: {
  readonly title: string
  readonly result: SearchResult
  readonly includeClarifications?: boolean
}) {
  const { t } = useTranslation()
  const heading = useId()
  const products = result.groups.flatMap((group) => group.products)
  if (includeClarifications) {
    products.push(
      ...result.blocks
        .filter((block) => block.kind === "unverified")
        .flatMap((block) => block.products),
    )
  }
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
            <li
              className={styles.item}
              key={product.family_id}
              style={staggerStyle(Math.min(index, 3))}
            >
              <div className={styles.cover}>
                <CatalogCover url={product.picture_url} vendor={product.vendor} />
              </div>
              <div lang="ru">
                <ProductLink destination={{ to: product.url }}>
                  <span className={styles.text}>
                    <strong title={product.name}>{product.name}</strong>
                    <span className={styles.category}>{product.category}</span>
                  </span>
                </ProductLink>
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <p>{t("search:empty")}</p>
      )}
    </section>
  )
}
