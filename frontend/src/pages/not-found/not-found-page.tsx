import { useLocation } from "react-router"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { ButtonLink } from "@/shared/ui"
import styles from "./not-found-page.module.css"

export function NotFoundPage() {
  const { t } = useTranslation()
  const { pathname } = useLocation()
  useDocumentTitle(t("common:notFound.title"))
  return (
    <div className={styles.page}>
      <div className={styles.plate} aria-hidden="true">
        <strong>{404}</strong>
        <img src="/brand/sticker.svg" alt="" width={180} height={160} />
      </div>
      <div className={styles.message}>
        <h1 className={styles.headline} tabIndex={-1}>
          {t("common:notFound.title")}
        </h1>
        <p>{t("common:notFound.description")}</p>
        <bdi className={styles.path}>{pathname}</bdi>
        <div className={styles.actions}>
          <ButtonLink to="/" icon="home">
            {t("common:action.home")}
          </ButtonLink>
          {pathname === "/design-system/example/404" ? (
            <ButtonLink to="/design-system#feedback" variant="secondary">
              {t("common:notFound.back")}
            </ButtonLink>
          ) : null}
        </div>
      </div>
    </div>
  )
}
