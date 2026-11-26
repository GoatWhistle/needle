import type { ReactNode } from "react"
import styles from "./section-header.module.css"

export interface SectionHeaderProps {
  readonly id: string
  readonly title: ReactNode
  readonly description?: ReactNode
  readonly as?: "h2" | "h3"
}

export function SectionHeader({ id, title, description, as: Heading = "h2" }: SectionHeaderProps) {
  return (
    <header className={styles.header}>
      <Heading id={id} className={styles.title}>
        {title}
      </Heading>
      {description ? <p className={styles.description}>{description}</p> : null}
    </header>
  )
}
