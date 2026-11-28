import { Link } from "react-router"
import { LocaleSwitch } from "@/features/locale-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import styles from "./store-menu.module.css"

export function StoreMenuBody({
  catalog,
  onNavigate,
}: {
  readonly catalog: string | null
  readonly onNavigate: () => void
}) {
  const { t } = useTranslation()
  return (
    <>
      {catalog !== null && (
        <nav className={styles.narrowLinks} aria-label={t("common:shell.sections")}>
          <Link to={catalog} className={styles.link} onClick={onNavigate} viewTransition>
            <Icon name="layers" size="sm" />
            {t("search:start.catalogButton")}
          </Link>
          <Link to="/staff" className={styles.link} onClick={onNavigate} viewTransition>
            <Icon name="activity-chart" size="sm" />
            {t("common:shell.staff")}
          </Link>
        </nav>
      )}
      <div className={styles.preferences}>
        <LocaleSwitch compact labelled />
        <ThemeSwitch compact labelled />
      </div>
    </>
  )
}
