import { useTranslation } from "@/shared/i18n"
import { Icon } from "@/shared/ui"
import styles from "./store-link.module.css"

export function StoreLink({ url, onClick }: { url: string; onClick: () => void }) {
  const { t } = useTranslation()
  if (!/^https?:\/\//i.test(url))
    return <span className={styles.missing}>{t("search:noLink")}</span>
  return (
    <a className={styles.link} href={url} target="_blank" rel="noreferrer" onClick={onClick}>
      <span>{t("search:store")}</span>
      <Icon name="external-link" size="sm" />
    </a>
  )
}
