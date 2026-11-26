import { Link, Outlet, ScrollRestoration, useMatch } from "react-router"
import { hasDemoStorefront } from "@/features/commerce-preview"
import { useTranslation } from "@/shared/i18n"
import { AppHeader } from "../app-header/app-header"
import styles from "./root-layout.module.css"
import { useRouteFocus } from "./use-route-focus"
import { useRouteMotion } from "./use-route-motion"

export function RootLayout() {
  const { t } = useTranslation()
  const storefront = useMatch("/demo")
  useRouteFocus()
  useRouteMotion()
  return (
    <div className={styles.shell} data-storefront={Boolean(storefront) && hasDemoStorefront}>
      <a className={styles.skip} href="#main">
        {t("common:shell.skip")}
      </a>
      <AppHeader />
      <main id="main" data-preference-content tabIndex={-1} className={styles.main}>
        <Outlet />
      </main>
      {!storefront && (
        <footer className={styles.footer}>
          <Link to="/search">{t("common:shell.search")}</Link>
          <Link to="/staff">{t("common:shell.staff")}</Link>
          <Link to="/design-system">{t("design:title")}</Link>
        </footer>
      )}
      <ScrollRestoration />
    </div>
  )
}
