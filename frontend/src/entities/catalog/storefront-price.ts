import { useFormatters, useTranslation } from "@/shared/i18n"
import type { CatalogCard } from "./index"

type StorefrontPrice = Pick<CatalogCard, "available" | "price_kopecks" | "price_varies">

export function useStorefrontPrice() {
  const { t } = useTranslation()
  const { money } = useFormatters()
  return (item: StorefrontPrice) => {
    if (!item.available) return t(item.price_kopecks ? "search:outStock" : "search:quote")
    const price = money(item.price_kopecks / 100, "RUB")
    return item.price_varies ? t("search:fromPrice", { price }) : price
  }
}
