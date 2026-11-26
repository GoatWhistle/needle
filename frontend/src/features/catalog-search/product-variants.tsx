import type { Product } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure } from "@/shared/ui"
import { FamilyVariants } from "./family-variants/family-variants"
import styles from "./product-row.module.css"

export function ProductVariants({
  product,
  onClick,
}: {
  readonly product: Product
  readonly onClick: (id: number) => void
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const attributes = Object.entries(product.attributes)
  if (product.variant_count < 2) return null
  return (
    <div className={styles.variants}>
      <Disclosure lazy label={t("search:variants", { count: product.variant_count })}>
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
        <FamilyVariants familyId={product.family_id} onClick={onClick} />
      </Disclosure>
    </div>
  )
}
