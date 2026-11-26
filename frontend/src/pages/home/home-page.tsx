import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { ButtonLink, TextField } from "@/shared/ui"
import styles from "./home-page.module.css"

export function HomePage() {
  const { t } = useTranslation()
  useDocumentTitle(null)
  return (
    <div className={styles.page}>
      <section className={styles.search}>
        <h1 className={styles.headline} tabIndex={-1}>
          {t("home:title")}
        </h1>
        <p>{t("home:description")}</p>
        <TextField
          label={t("home:search.label")}
          placeholder={t("home:search.placeholder")}
          hint={t("home:search.hint")}
          prefix="search"
          disabled
        />
        <ButtonLink to="/design-system" variant="secondary" icon="arrow-down-right">
          {t("home:system.action")}
        </ButtonLink>
      </section>
      <figure className={styles.material}>
        <img
          src="/design/optical-disc.webp"
          alt={t("home:material.alt")}
          width={1440}
          height={960}
          fetchPriority="high"
        />
        <figcaption>
          <span>{t("home:material.name")}</span>
          <strong>{t("home:material.size")}</strong>
        </figcaption>
      </figure>
    </div>
  )
}
