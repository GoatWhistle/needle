import { Link } from "react-router"
import { hasDemoStorefront } from "@/features/commerce-preview"
import { useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import styles from "./catalogue-cover.module.css"
import { MaterialPlate } from "./material-plate"

export function CatalogueCover() {
  const { t } = useTranslation()
  return (
    <header className={styles.cover}>
      <div className={styles.intro}>
        <h1 tabIndex={-1} className={styles.title}>
          {t("design:title")}
        </h1>
        <div className={styles.explainer}>
          <p>{t("design:description")}</p>
          {hasDemoStorefront ? (
            <Link to="/demo" className={styles.demo} viewTransition>
              {t("home:demo.action")}
              <Icon name="arrow-down-right" size="sm" />
            </Link>
          ) : null}
        </div>
      </div>
      <MaterialPlate />

      <div className={styles.shortcuts}>
        <a href="#assets">
          {t("design:chapters.assets")}
          <Icon name="arrow-down-right" size="sm" />
        </a>
        <a href="#layout">
          {t("design:chapters.layout")}
          <Icon name="arrow-down-right" size="sm" />
        </a>
        <a href="#motion">
          {t("design:cover.transitions")}
          <Icon name="arrow-down-right" size="sm" />
        </a>
      </div>
    </header>
  )
}
