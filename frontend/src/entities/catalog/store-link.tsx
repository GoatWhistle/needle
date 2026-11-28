import { useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import styles from "./store-link.module.css"

export function StoreLink({
  url,
  onClick,
  iconOnly = false,
}: {
  url: string
  onClick: () => void
  iconOnly?: boolean
}) {
  const { t } = useTranslation()
  if (!/^https?:\/\//i.test(url))
    return <span className={styles.missing}>{t("search:noLink")}</span>
  return (
    <a
      className={styles.link}
      data-icon-only={iconOnly}
      title={iconOnly ? t("search:store") : undefined}
      href={url}
      target="_blank"
      rel="noreferrer"
      onClick={onClick}
    >
      <span className={iconOnly ? "visually-hidden" : undefined}>{t("search:store")}</span>
      <Icon name="external-link" size="sm" />
    </a>
  )
}
