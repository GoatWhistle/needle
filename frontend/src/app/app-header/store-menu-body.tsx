import { Link, useSearchParams } from "react-router"
import { BuyerProfile, buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { DemoSwitch } from "@/features/demo-switch/demo-switch"
import { LocaleSwitch } from "@/features/locale-switch"
import { ModelModeSwitch } from "@/features/model-mode/model-mode-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useDemoLayer } from "@/shared/demo-layer"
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
  const demo = useDemoLayer()
  const [params, setParams] = useSearchParams()

  function changeProfile(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }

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
        <LocaleSwitch compact />
        <ThemeSwitch compact />
      </div>
      <div className={styles.demo}>
        <DemoSwitch />
        {demo && (
          <div className={styles.demoControls}>
            <ModelModeSwitch />
            {catalog !== null && (
              <BuyerProfile value={buyerProfileId(params)} onChange={changeProfile} />
            )}
          </div>
        )}
      </div>
    </>
  )
}
