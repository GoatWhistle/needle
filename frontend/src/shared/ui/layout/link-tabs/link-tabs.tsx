import { Link } from "react-router"
import { Icon, type IconName } from "../../primitives/icon/icon"
import styles from "./link-tabs.module.css"

export interface LinkTab {
  readonly to: string
  readonly label: string
  readonly current: boolean
  readonly icon?: IconName
  readonly state?: unknown
}

interface LinkTabsProps {
  readonly label: string
  readonly tabs: readonly LinkTab[]
  readonly replace?: boolean
}

export function LinkTabs({ label, tabs, replace = false }: LinkTabsProps) {
  return (
    <nav className={styles.tabs} aria-label={label}>
      {tabs.map((tab) => (
        <Link
          className={styles.tab}
          key={tab.to}
          to={tab.to}
          replace={replace}
          state={tab.state}
          aria-current={tab.current ? "page" : undefined}
        >
          {tab.icon && <Icon name={tab.icon} size="sm" />}
          {tab.label}
        </Link>
      ))}
    </nav>
  )
}
