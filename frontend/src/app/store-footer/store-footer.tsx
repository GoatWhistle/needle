import { Link, useSearchParams } from "react-router"
import { categories } from "@/features/catalog-browse/catalog-shortcuts"
import { buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import styles from "./store-footer.module.css"

function SupplierMark({ label }: { readonly label: string }) {
  return (
    <>
      {label}
      <Icon name="external-link" size="sm" />
    </>
  )
}

export function StoreFooter() {
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const profile = buyerProfileId(params)
  function search(query: string) {
    const next = new URLSearchParams({ q: query })
    if (profile !== null) next.set("profile", String(profile))
    return `/search?${next}`
  }
  return (
    <footer className={styles.footer}>
      <nav aria-label={t("common:footer.categories")}>
        <strong>{t("common:footer.categories")}</strong>
        <ul>
          {categories.map((category) => (
            <li key={category}>
              <Link
                className={styles.link}
                to={search(t(`search:categoryQueries.${category}`, { lng: "ru" }))}
                viewTransition
              >
                {t(`search:categoryLabels.${category}`)}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <nav aria-label={t("search:start.store")}>
        <strong>{t("search:start.store")}</strong>
        <ul>
          <li>
            <a
              className={styles.link}
              href="https://store.softline.ru/b2b/"
              target="_blank"
              rel="noreferrer"
            >
              <SupplierMark label={t("common:footer.business")} />
            </a>
          </li>
          <li>
            <a
              className={styles.link}
              href="https://store.softline.ru/delivery_info/"
              target="_blank"
              rel="noreferrer"
            >
              <SupplierMark label={t("common:footer.delivery")} />
            </a>
          </li>
          <li>
            <a
              className={styles.link}
              href="https://store.softline.ru/contacts/"
              target="_blank"
              rel="noreferrer"
            >
              <SupplierMark label={t("common:footer.contacts")} />
            </a>
          </li>
          <li>
            <a
              className={styles.link}
              href="https://store.softline.ru/writeorder/"
              target="_blank"
              rel="noreferrer"
            >
              <SupplierMark label={t("common:footer.quote")} />
            </a>
          </li>
        </ul>
      </nav>
      <p>{t("common:footer.about")}</p>
    </footer>
  )
}
