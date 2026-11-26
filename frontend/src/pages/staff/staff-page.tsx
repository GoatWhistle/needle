import { EvaluationComparison, SearchActivity } from "@/features/search-analytics"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { PageHeader } from "@/shared/ui"
import styles from "./staff-page.module.css"

export function StaffPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("staff:title"))

  return (
    <div className={styles.page}>
      <PageHeader title={t("staff:title")} description={t("staff:description")} />
      <SearchActivity />
      <EvaluationComparison />
    </div>
  )
}
