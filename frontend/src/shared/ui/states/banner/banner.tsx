import { clsx } from "clsx"
import type { ReactNode } from "react"
import { STATUS_ICONS, type StatusTone } from "../../data-display/status-badge/status-badge"
import { Icon } from "../../primitives/icon/icon"
import styles from "./banner.module.css"

export interface BannerProps {
  readonly title: ReactNode
  readonly children?: ReactNode
  readonly tone?: StatusTone
  readonly actions?: ReactNode
  readonly live?: "off" | "polite" | "assertive"
  readonly className?: string
}

const TONE_CLASS: Readonly<Record<StatusTone, string | undefined>> = {
  neutral: styles.neutral,
  success: styles.success,
  warning: styles.warning,
  danger: styles.danger,
}

export function Banner({
  title,
  children,
  tone = "neutral",
  actions,
  live = "off",
  className,
}: BannerProps) {
  return (
    <div
      className={clsx(styles.banner, TONE_CLASS[tone], className)}
      role={live === "assertive" ? "alert" : live === "polite" ? "status" : undefined}
    >
      <Icon name={STATUS_ICONS[tone]} />
      <div className={styles.content}>
        <p className={styles.title}>{title}</p>
        {children ? <div className={styles.description}>{children}</div> : null}
        {actions ? <div className={styles.actions}>{actions}</div> : null}
      </div>
    </div>
  )
}
