import type { ReactNode } from "react"
import { SectionHeader } from "@/shared/ui"
import styles from "./section-toolbar.module.css"

interface SectionToolbarProps {
  readonly id: string
  readonly title: string
  readonly children?: ReactNode
}

export function SectionToolbar({ id, title, children }: SectionToolbarProps) {
  return (
    <div className={styles.toolbar}>
      <SectionHeader id={id} title={title} />
      {children && <div className={styles.controls}>{children}</div>}
    </div>
  )
}
