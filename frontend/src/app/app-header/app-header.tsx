import type { Ref } from "react"
import { Link, useMatch, useSearchParams } from "react-router"
import { buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { useTranslation } from "@/shared/i18n"
import { useTheme } from "@/shared/theme"
import { Icon } from "@/shared/ui"
import styles from "./app-header.module.css"
import { HeaderPreferences } from "./header-preferences"
import { StoreMenu } from "./store-menu"

export function AppHeader({ searchRef }: { readonly searchRef: Ref<HTMLDivElement> }) {
  const { t } = useTranslation()
  const { theme } = useTheme()
  const buyer = Boolean(useMatch("/search"))
  const [params] = useSearchParams()
  const profile = buyerProfileId(params)
  const home = buyer && profile !== null ? `/search?profile=${profile}` : "/search"
  const catalog =
    profile === null ? "/search?view=catalog" : `/search?view=catalog&profile=${profile}`
  return (
    <header className={styles.header} data-route-header data-buyer={buyer}>
      <Link to={home} viewTransition className={styles.brand}>
        <picture>
          {buyer && (
            <source
              media="(max-width: 47.99rem)"
              srcSet={`/brand/mascot-${theme}.svg`}
              width={100}
              height={100}
            />
          )}
          <img
            src={`/brand/lockup-${theme}.svg`}
            width={427}
            height={98}
            alt={t("common:app.name")}
          />
        </picture>
      </Link>
      {buyer ? (
        <>
          <Link to={catalog} className={styles.catalog} viewTransition>
            <Icon name="menu" size="sm" />
            {t("search:start.catalogButton")}
          </Link>
          <div ref={searchRef} className={styles.searchSlot} />
          <a
            href="https://store.softline.ru/writeorder/"
            className={styles.quote}
            target="_blank"
            rel="noreferrer"
          >
            {t("search:start.requestPrice")} <Icon name="external-link" size="sm" />
          </a>
          <Link to="/staff" className={styles.staff} viewTransition>
            <Icon name="activity-chart" size="sm" />
            {t("common:shell.staff")}
          </Link>
          <StoreMenu catalog={catalog} demo />
          <HeaderPreferences />
          <StoreMenu catalog={catalog} />
        </>
      ) : (
        <div className={styles.controls}>
          <Link to={home} className={styles.utility} aria-label={t("common:shell.buyer")}>
            <Icon name="search" size="sm" />
            <span>{t("common:shell.buyer")}</span>
          </Link>
          <StoreMenu catalog={null} demo />
          <HeaderPreferences />
        </div>
      )}
    </header>
  )
}
