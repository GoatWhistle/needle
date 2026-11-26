import { EvaluationComparison, SearchActivity } from "@/features/search-analytics"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { Icon, PageHeader } from "@/shared/ui"
import styles from "./staff-page.module.css"

export function StaffPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("staff:title"))

  return (
    <div className={styles.page}>
      <PageHeader
        title={t("staff:title")}
        description={t("staff:description")}
        actions={
          <nav className={styles.links} aria-label={t("staff:sections")}>
            <a href="#staff-analyst">
              <Icon name="frame" size="sm" />
              {t("staff:proposals.title")}
            </a>
            <a href="#staff-benchmarks">
              <Icon name="layers" size="sm" />
              {t("staff:evaluation.title")}
            </a>
          </nav>
        }
      />
      <SearchActivity />
      <EvaluationComparison />
    </div>
  )
}
