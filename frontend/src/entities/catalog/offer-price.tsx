import { clsx } from "clsx"
import { useFormatters, useTranslation } from "@/shared/i18n"
import type { Product } from "."
import styles from "./offer-price.module.css"

export function OfferPrice({
  product,
  size = "row",
  showFamilyStart = true,
}: {
  readonly product: Pick<Product, "price_kopecks" | "old_price_kopecks" | "min_price_kopecks">
  readonly size?: "row" | "compact"
  readonly showFamilyStart?: boolean
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const { price_kopecks: price, old_price_kopecks: old, min_price_kopecks: lowest } = product
  return (
    <span className={clsx(styles.price, size === "compact" && styles.compact)}>
      <strong>{price > 0 ? format.money(price / 100, "RUB") : t("search:quote")}</strong>
      {price > 0 && old > price && <del>{format.money(old / 100, "RUB")}</del>}
      {showFamilyStart && lowest != null && lowest < price && (
        <span>{t("search:familyStart", { price: format.money(lowest / 100, "RUB") })}</span>
      )}
    </span>
  )
}
