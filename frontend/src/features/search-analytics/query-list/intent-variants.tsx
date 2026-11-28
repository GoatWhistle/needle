import type { components } from "@/shared/api"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure, Icon } from "@/shared/ui"
import styles from "./query-list.module.css"

type Variant = components["schemas"]["QueryVariantSchema"]

export function IntentReading({
  query,
  decoded,
}: {
  readonly query: string
  readonly decoded?: string | null | undefined
}) {
  return (
    <span className={styles.reading} lang="ru">
      <bdi>{query}</bdi>
      {decoded && (
        <>
          <Icon name="arrow-right" size="sm" />
          <bdi>{decoded}</bdi>
        </>
      )}
    </span>
  )
}

export function IntentVariants({ variants }: { readonly variants: readonly Variant[] }) {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  if (variants.length < 2) return null
  return (
    <Disclosure
      lazy
      appearance="row"
      label={t("staff:intents.variants", { count: variants.length })}
    >
      <ul className={styles.variants}>
        {variants.map((variant) => (
          <li key={variant.query}>
            <IntentReading query={variant.query} decoded={variant.decoded} />
            <span>{integer(variant.count)}</span>
          </li>
        ))}
      </ul>
    </Disclosure>
  )
}
