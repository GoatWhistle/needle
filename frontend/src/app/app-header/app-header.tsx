import { Link, useLocation } from "react-router"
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
      <div className={styles.controls}>
        <LocaleSwitch compact />
        <ThemeSwitch compact />
      </div>
    </header>
  )
}
