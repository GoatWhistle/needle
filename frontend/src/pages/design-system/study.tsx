import type { ReactNode } from "react"
import { SectionHeader } from "@/shared/ui"
import styles from "./study.module.css"

export interface StudyProps {
  readonly id: string
  readonly title: string
  readonly description?: string
  readonly children: ReactNode
}

export function Study({ id, title, description, children }: StudyProps) {
  const heading = `${id}-heading`
  return (
    <section id={id} aria-labelledby={heading} className={styles.study}>
      <SectionHeader id={heading} title={title} description={description} />
      {children}
    </section>
  )
}
