import { Link, NavLink, useLocation } from "react-router"
import { LocaleSwitch } from "@/features/locale-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useTranslation } from "@/shared/i18n"
import { useTheme } from "@/shared/theme"
import styles from "./app-header.module.css"

export function AppHeader() {
  const { t } = useTranslation()
  const { theme } = useTheme()
  const { pathname } = useLocation()
  return (
    <header className={styles.header} data-route-header>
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
      {pathname === "/search" || pathname === "/staff" ? (
        <nav className={styles.navigation} aria-label={t("common:shell.navigation")}>
          <NavLink to="/search" viewTransition>
            {t("common:shell.search")}
          </NavLink>
          <NavLink to="/staff" viewTransition>
            {t("common:shell.staff")}
          </NavLink>
        </nav>
      ) : null}
      <div className={styles.controls}>
        <LocaleSwitch compact />
        <ThemeSwitch compact />
      </div>
    </header>
  )
}
