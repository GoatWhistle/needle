import { Link, useLocation } from "react-router"
import { ModelModeSwitch } from "@/features/model-mode/model-mode-switch"
import { SearchActivity } from "@/features/search-analytics"
import { useDemoLayer } from "@/shared/demo-layer"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { Icon, type IconName } from "@/shared/ui"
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
    id: "#staff-gaps",
    key: "staff:gaps.title",
    title: "staff:gaps.title",
    description: "staff:gaps.intro",
    icon: "documents",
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
  const demo = useDemoLayer()
  return (
    <div className={styles.page}>
      <header className={styles.banner} id={current.id.slice(1) || "staff-overview"} tabIndex={-1}>
        <div>
          <h1 className={styles.title} tabIndex={-1}>
            {t(current.title)}
          </h1>
          <p>{t(current.description)}</p>
        </div>
        {demo && <ModelModeSwitch />}
      </header>
      <nav className={styles.links} aria-label={t("staff:sections")}>
        {sections.map((section) => (
          <Link
            className={styles.navItem}
            key={section.id}
            to={`/staff${section.id}`}
            aria-current={section === current ? "page" : undefined}
          >
            <Icon name={section.icon} size="sm" />
            {t(section.key)}
          </Link>
        ))}
      </nav>
      <SearchActivity section={current.id} />
    </div>
  )
}
