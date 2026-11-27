import { useId } from "react"
import type { Product } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Card, Icon, SectionHeader, StatusBadge } from "@/shared/ui"
import { LicenseChecks } from "./license-conditions"
import styles from "./product-row.module.css"
import { ProductVariants } from "./product-variants"
import { useOfferFacts } from "./use-offer-facts"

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

interface ProductRowProps {
  readonly product: Product
  readonly onClick: (id: number) => void
  readonly matched?: readonly string[]
  readonly showVerdict: boolean
}

export function ProductRow({ product: p, onClick, matched = [], showVerdict }: ProductRowProps) {
  const { t } = useTranslation()
  const format = useFormatters()
  const heading = useId()
  const edition = p.position_name?.trim()
  const inStock = p.in_stock ?? p.available
  const exact = p.role === "exact" || (!p.role && p.verdict === "exact")
  const verdict =
    p.role === "complement" ? "search:complementRole" : verdicts[p.verdict as keyof typeof verdicts]
  const href = /^https?:\/\//i.test(p.url) ? p.url : undefined
  const facts = useOfferFacts(p.attributes, matched).filter(
    (fact) =>
      fact.group !== "licence" || !p.constraint_checks?.some((check) => check.field === "purchase"),
  )
  return (
    <Card as="article" className={styles.row} aria-labelledby={heading}>
      <div className={styles.details}>
        <div className={styles.thumb}>
          <CatalogCover url={p.picture_url} vendor={p.vendor} />
        </div>
        <div className={styles.identity}>
          <p className={styles.vendor} lang="ru">
            {p.vendor}
          </p>
          <SectionHeader
            id={heading}
            as="h3"
            title={
              <span title={p.position_name || p.name} lang="ru">
                {p.name}
              </span>
            }
          />
          {!inStock ? (
            <StatusBadge className={styles.verdict}>{t("search:outStock")}</StatusBadge>
          ) : (
            showVerdict &&
            verdict && (
              <StatusBadge className={styles.verdict} tone={exact ? "success" : "neutral"}>
                {t(verdict)}
              </StatusBadge>
            )
          )}
        </div>
      </div>
      <div className={styles.specification}>
        {edition && edition !== p.name && (
          <p className={styles.edition} lang="ru">
            {edition}
          </p>
        )}
        {facts.length > 0 && (
          <ul className={styles.facts}>
            {facts.map((fact) => (
              <li className={styles.fact} data-matched={fact.matched} key={fact.group}>
                {fact.matched ? (
                  t("search:matchedFact", { value: fact.value })
                ) : (
                  <span lang="ru">{fact.value}</span>
                )}
              </li>
            ))}
          </ul>
        )}
        {p.compatibility && Object.keys(p.compatibility.matched).length > 0 && (
          <dl className={styles.attributes}>
            {Object.entries(p.compatibility.matched).map(([key, values]) => (
              <div key={key}>
                <dt>
                  {dimensions[key as keyof typeof dimensions]
                    ? t(dimensions[key as keyof typeof dimensions])
                    : key}
                </dt>
                <dd lang="ru">{format.list(values)}</dd>
              </div>
            ))}
          </dl>
        )}
        <LicenseChecks checks={p.constraint_checks} />
        <ProductVariants product={p} onClick={onClick} />
      </div>
      <div className={styles.offer}>
        <OfferPrice product={p} inStock={inStock} />
        {href ? (
          <a
            className={styles.purchase}
            href={href}
            target="_blank"
            rel="noreferrer"
            onClick={() => onClick(p.family_id)}
          >
            <span>{t("search:store")}</span>
            <Icon name="external-link" size="sm" />
          </a>
        ) : (
          <span className={styles.noPurchase}>{t("search:noLink")}</span>
        )}
      </div>
    </Card>
  )
}

function OfferPrice({ product: p, inStock }: { product: Product; inStock: boolean }) {
  const { t } = useTranslation()
  const format = useFormatters()
  return (
    <div className={styles.price}>
      <strong>
        {p.price_kopecks > 0 ? format.money(p.price_kopecks / 100, "RUB") : t("search:quote")}
      </strong>
      {p.min_price_kopecks != null && p.min_price_kopecks < p.price_kopecks && (
        <span>
          {t("search:familyStart", { price: format.money(p.min_price_kopecks / 100, "RUB") })}
        </span>
      )}
      {p.price_kopecks > 0 && p.old_price_kopecks > p.price_kopecks && (
        <del>{format.money(p.old_price_kopecks / 100, "RUB")}</del>
      )}
      {inStock && <span>{t("search:inStock")}</span>}
    </div>
  )
}
