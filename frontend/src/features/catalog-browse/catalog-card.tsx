import type { CatalogCard as CatalogItem } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Card, Icon, SectionHeader } from "@/shared/ui"
import styles from "./catalog-card.module.css"

export function CatalogCard({ item }: { readonly item: CatalogItem }) {
  const { t } = useTranslation()
  const format = useFormatters()
  const url = /^https?:\/\//i.test(item.url) ? item.url : undefined
  return (
    <Card as="article" className={styles.card}>
      <div className={styles.art}>
        <CatalogCover vendor={item.vendor} url={item.picture_url} />
      </div>
      <div className={styles.offer}>
        <strong>
          {item.available
            ? t("search:fromPrice", { price: format.money(item.price_kopecks / 100, "RUB") })
            : t(item.price_kopecks ? "search:outStock" : "search:quote")}
        </strong>
        {url && <Icon name="external-link" size="sm" />}
      </div>
      <div className={styles.details}>
        <p className={styles.vendor} lang="ru">
          {item.vendor}
        </p>
        <SectionHeader
          as="h3"
          id={`family-${item.family_id}`}
          title={
            url ? (
              <a href={url} target="_blank" rel="noreferrer">
                {item.name}
              </a>
            ) : (
              item.name
            )
          }
        />
        <p className={styles.category} lang="ru">
          {item.category}
        </p>
      </div>
    </Card>
  )
}
