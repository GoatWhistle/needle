import { useLocation } from "react-router"
import { SearchActivity } from "@/features/search-analytics"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { type IconName, LinkTabs } from "@/shared/ui"
import styles from "./staff-page.module.css"

const sections = [
  {
    id: "",
    key: "staff:overview",
    title: "staff:title",
    description: "staff:description",
    icon: "activity-chart",
  },
  {
    id: "#staff-analyst",
    key: "staff:analyst",
    title: "staff:proposals.title",
    description: "staff:analystIntro",
    icon: "frame",
  },
  {
    id: "#staff-benchmarks",
    key: "staff:runsNav",
    title: "staff:evaluation.title",
    description: "staff:evaluation.description",
    icon: "compare",
  },
] as const satisfies ReadonlyArray<{
  id: string
  key: string
  title: string
  description: string
  icon: IconName
}>

export function StaffPage() {
  const { hash } = useLocation()
  const { t } = useTranslation()
  const current = sections.find((section) => section.id === hash) ?? sections[0]
  useDocumentTitle(t(current.title))
  return (
    <div className={styles.page}>
      <header className={styles.banner} id={current.id.slice(1) || "staff-overview"} tabIndex={-1}>
        <div>
          <h1 className={styles.title} tabIndex={-1}>
            {t(current.title)}
          </h1>
          <p>{t(current.description)}</p>
        </div>
      </header>
      <div className={styles.links}>
        <LinkTabs
          label={t("staff:sections")}
          tabs={sections.map((section) => ({
            to: `/staff${section.id}`,
            label: t(section.key),
            icon: section.icon,
            current: section === current,
          }))}
        />
      </div>
      <SearchActivity section={current.id} />
    </div>
  )
}
