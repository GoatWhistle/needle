import { clsx } from "clsx"
import { type ReactNode, useId } from "react"
import { SectionHeader } from "@/shared/ui"
import { CatalogCover } from "./catalog-cover"
import styles from "./product-card.module.css"

interface ProductCardProps {
  readonly density: "row" | "tile"
  readonly name: string
  readonly vendor: string
  readonly pictureUrl?: string | null | undefined
  readonly title?: ReactNode
  readonly facts?: ReactNode
  readonly price: ReactNode
  readonly actions?: ReactNode
  readonly className?: string | undefined
}

export function ProductCard({
  density,
  name,
  vendor,
  pictureUrl,
  title,
  facts,
  price,
  actions,
  className,
}: ProductCardProps) {
  const heading = useId()
  return (
    <article
      className={clsx(density === "row" ? styles.row : styles.tile, className)}
      aria-labelledby={heading}
      data-result-row={density === "row" ? true : undefined}
    >
      <div className={styles.cover}>
        <CatalogCover url={pictureUrl ?? null} vendor={vendor} />
      </div>
      <div className={styles.identity}>
        <span className={styles.vendor} lang="ru">
          {vendor}
        </span>
        <SectionHeader id={heading} as="h3" title={title ?? <span lang="ru">{name}</span>} />
      </div>
      {facts && <div className={styles.facts}>{facts}</div>}
      <div className={styles.offer}>
        {price}
        {actions && <div className={styles.actions}>{actions}</div>}
      </div>
    </article>
  )
}
