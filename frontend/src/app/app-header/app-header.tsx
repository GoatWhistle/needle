import { Link, NavLink, useLocation } from "react-router"
import { LocaleSwitch } from "@/features/locale-switch"
import { ModelModeSwitch } from "@/features/model-mode/model-mode-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useTranslation } from "@/shared/i18n"
import { useTheme } from "@/shared/theme"
import { Icon } from "@/shared/ui"
import styles from "./app-header.module.css"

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
        {pathname === "/demo" ? (
          <Link
            to="/design-system"
            viewTransition
            className={styles.system}
            aria-label={t("design:title")}
          >
            {t("common:shell.system")}
          </Link>
        ) : null}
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
      {product && <ModelModeSwitch />}
      <div className={styles.controls}>
        <LocaleSwitch compact />
        <ThemeSwitch compact />
      </div>
    </header>
  )
}
