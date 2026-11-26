import { Link, NavLink, useLocation } from "react-router"
import { LocaleSwitch } from "@/features/locale-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useTranslation } from "@/shared/i18n"
import { useTheme } from "@/shared/theme"
import { Icon } from "@/shared/ui"
import styles from "./app-header.module.css"
import { DemoMenu } from "./demo-menu"

export function AppHeader() {
  const { t } = useTranslation()
  const { theme } = useTheme()
  const { pathname } = useLocation()
  const product = pathname === "/search" || pathname === "/staff"
  return (
    <header className={styles.header} data-route-header data-product={product}>
      <div className={styles.identity}>
        <Link to="/" viewTransition className={styles.brand}>
          <img
            src={`/brand/lockup-${theme}.svg`}
            width={427}
            height={98}
            alt={t("common:app.name")}
          />
        </Link>
      </div>
      <nav className={styles.navigation} aria-label={t("common:shell.navigation")}>
        <NavLink className={() => styles.navItem} to="/search" viewTransition>
          <Icon name="search" size="sm" />
          {t("common:shell.search")}
        </NavLink>
        <NavLink className={() => styles.navItem} to="/staff" viewTransition>
          <Icon name="activity-chart" size="sm" />
          {t("common:shell.staff")}
        </NavLink>
      </nav>
      {pathname === "/search" && <DemoMenu />}
      <div className={styles.controls}>
        <LocaleSwitch compact />
        <ThemeSwitch compact />
      </div>
    </header>
  )
}
