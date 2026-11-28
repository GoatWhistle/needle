import { Link } from "react-router"
import type { CatalogCard as CatalogItem } from "@/entities/catalog"
import { ProductCard } from "@/entities/catalog/product-card"
import { useStorefrontPrice } from "@/entities/catalog/storefront-price"
import { useTranslation } from "@/shared/i18n"
import { Icon, Skeleton } from "@/shared/ui"
import styles from "./catalog-card.module.css"

export function CatalogCard({
  item,
  searchTo,
}: {
  readonly item: CatalogItem
  readonly searchTo?: string
}) {
  const { t } = useTranslation()
  const price = useStorefrontPrice()
  const supplier = /^https?:\/\//i.test(item.url) ? item.url : undefined
  const destination = searchTo ?? supplier
  const external = !searchTo && Boolean(supplier)
  return (
    <ProductCard
      density="tile"
      className={styles.card}
      name={item.name}
      vendor={item.vendor}
      pictureUrl={item.picture_url}
      title={
        destination ? (
          <Link
            className={styles.title}
            to={destination}
            viewTransition={Boolean(searchTo)}
            target={external ? "_blank" : undefined}
            rel={external ? "noreferrer" : undefined}
            lang="ru"
          >
            {item.name}
          </Link>
        ) : undefined
      }
      facts={!searchTo && <span lang="ru">{item.category}</span>}
      price={<strong>{price(item)}</strong>}
      actions={
        searchTo ? (
          <Icon name="arrow-right" size="sm" />
        ) : external ? (
          <span className={styles.supplier}>
            {t("search:start.store")} <Icon name="external-link" size="sm" />
          </span>
        ) : undefined
      }
    />
  )
}

export function CatalogCardPlaceholder() {
  return (
    <div className={styles.placeholder}>
      <div className={styles.art}>
        <Skeleton shape="block" className={styles.coverBone} />
      </div>
      <Skeleton lines={2} />
      <Skeleton className={styles.priceBone} />
    </div>
  )
}
