import { clsx } from "clsx"
import type { ReactNode } from "react"
import styles from "./scroll-area.module.css"

export interface ScrollAreaProps {
  readonly children: ReactNode
  readonly label: string
  readonly axis?: "block" | "inline"
  readonly className?: string | undefined
}

export function ScrollArea({ children, label, axis = "block", className }: ScrollAreaProps) {
  return (
    <section
      // biome-ignore lint/a11y/noNoninteractiveTabindex: A scrollable viewport requires keyboard focus.
      tabIndex={0}
      aria-label={label}
      data-axis={axis}
      className={clsx(styles.area, className)}
    >
      {children}
    </section>
  )
}
