import { useId } from "react"
import type { Product } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Card, Disclosure, Icon, SectionHeader, StatusBadge } from "@/shared/ui"
import { FamilyVariants } from "./family-variants/family-variants"
import styles from "./product-row.module.css"

const roles = {
  exact: "search:exact",
  replacement: "search:substitute",
  complement: "search:complementRole",
  unpriced: "search:unpricedRole",
  requested: "search:outStock",
} as const

const dimensions = {
  os: "search:compatOs",
  platform: "search:compatPlatform",
  version: "search:compatVersion",
} as const

const verdicts = {
  exact: "search:exact",
  substitute: "search:substitute",
  alternative: "search:alternative",
} as const

interface Props {
  product: Product
  onClick: (id: number) => void
  matched?: readonly string[]
  showVerdict: boolean
}

export function ProductRow({ product: p, onClick, matched = [], showVerdict }: Props) {
  const { t } = useTranslation()
  const id = useId()
  const format = useFormatters()
  const verdict = p.role ? roles[p.role] : verdicts[p.verdict as keyof typeof verdicts]
  const inStock = p.in_stock ?? p.available
  const attributes = Object.entries(p.attributes)
  const matches = [
    ...new Set(
      attributes
        .flatMap(([, values]) => values)
        .filter((value) =>
          matched.some((term) => value.toLocaleLowerCase().includes(term.toLocaleLowerCase())),
        ),
    ),
  ]
  const href = /^https?:\/\//i.test(p.url) ? p.url : undefined
  return (
    <Card as="article" className={styles.row}>
      <div className={styles.product}>
        {
          <div className={styles.thumb}>
            <CatalogCover url={p.picture_url} vendor={p.vendor} />
          </div>
        }
        <div className={styles.identity}>
          <p className={styles.vendor} lang="ru">
            {p.vendor}
          </p>
          <SectionHeader id={id} as="h3" title={<span lang="ru">{p.name}</span>} />
          <p className={styles.category} lang="ru">
            {p.category}
          </p>
          {showVerdict && verdict && <span className={styles.verdict}>{t(verdict)}</span>}
        </div>
      </div>
      <div className={styles.variant}>
        {showVerdict && p.compatibility && (
          <dl className={styles.attributes}>
            {Object.entries(p.compatibility.matched).map(([key, values]) => (
              <div key={key}>
                <dt>
                  {dimensions[key as keyof typeof dimensions]
                    ? t(dimensions[key as keyof typeof dimensions])
                    : key}
                </dt>
                <dd>{format.list(values)}</dd>
              </div>
            ))}
          </dl>
        )}
        <p className={styles.caption}>{t("search:representative")}</p>
        <p lang="ru">{p.position_name}</p>
        {matches.length > 0 && (
          <strong className={styles.verdict} lang="ru">
            {format.list(matches)}
          </strong>
        )}
      </div>
      <div className={styles.offer}>
        <strong>
          {p.price_kopecks > 0 ? format.money(p.price_kopecks / 100, "RUB") : t("search:quote")}
        </strong>
        {p.min_price_kopecks != null && p.min_price_kopecks < p.price_kopecks && (
          <span>
            {t("search:fromPrice", { price: format.money(p.min_price_kopecks / 100, "RUB") })}
          </span>
        )}
        {p.price_kopecks > 0 && p.old_price_kopecks > p.price_kopecks && (
          <del>{format.money(p.old_price_kopecks / 100, "RUB")}</del>
        )}
        <StatusBadge tone={inStock ? "success" : "warning"}>
          {t(inStock ? "search:inStock" : "search:outStock")}
        </StatusBadge>
        {href ? (
          <a href={href} target="_blank" rel="noreferrer" onClick={() => onClick(p.family_id)}>
            {t("search:store")}
            <Icon name="external-link" size="sm" />
          </a>
        ) : (
          <span>{t("search:noLink")}</span>
        )}
      </div>
      <div className={styles.variants}>
        <Disclosure lazy label={t("search:variants", { count: p.variant_count })}>
          {attributes.length > 0 && (
            <Disclosure label={t("search:representativeSpecs")}>
              <dl className={styles.attributes} lang="ru">
                {attributes.map(([name, values]) => (
                  <div key={name}>
                    <dt>{name}</dt>
                    <dd>{format.list(values)}</dd>
                  </div>
                ))}
              </dl>
            </Disclosure>
          )}
          <FamilyVariants key={p.family_id} familyId={p.family_id} onClick={onClick} />
        </Disclosure>
      </div>
    </Card>
  )
}
