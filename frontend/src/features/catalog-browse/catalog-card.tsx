import { Link } from "react-router"
import type { CatalogCard as CatalogItem } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Icon, SectionHeader, Skeleton } from "@/shared/ui"
import styles from "./catalog-card.module.css"

export function CatalogCard({
  item,
  searchTo,
}: {
  readonly item: CatalogItem
  readonly searchTo?: string
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const supplier = /^https?:\/\//i.test(item.url) ? item.url : undefined
  const destination = searchTo ?? supplier
  const external = !searchTo && Boolean(supplier)
  return (
    <article className={styles.card} aria-labelledby={`family-${item.family_id}`}>
      <div className={styles.art}>
        <CatalogCover vendor={item.vendor} url={item.picture_url} />
      </div>
      <div className={styles.details}>
        <p className={styles.vendor} lang="ru">
          {item.vendor}
        </p>
        <SectionHeader
          as="h3"
          id={`family-${item.family_id}`}
          title={
            destination ? (
              <Link
                to={destination}
                viewTransition={Boolean(searchTo)}
                target={external ? "_blank" : undefined}
                rel={external ? "noreferrer" : undefined}
                aria-describedby={`offer-${item.family_id}`}
                lang="ru"
              >
                {item.name}
              </Link>
            ) : (
              <span lang="ru">{item.name}</span>
            )
          }
        />
        {!searchTo && (
          <p className={styles.category} lang="ru">
            {item.category}
          </p>
        )}
      </div>
      <div className={styles.offer} id={`offer-${item.family_id}`}>
        <strong>
          {item.available
            ? t("search:fromPrice", { price: format.money(item.price_kopecks / 100, "RUB") })
            : t(item.price_kopecks ? "search:outStock" : "search:quote")}
        </strong>
        {searchTo && <Icon name="arrow-right" size="sm" className={styles.arrow} />}
        {external && (
          <span className={styles.supplier}>
            {t("search:start.store")} <Icon name="external-link" size="sm" />
          </span>
        )}
      </div>
    </article>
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
