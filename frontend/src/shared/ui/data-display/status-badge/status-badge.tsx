import { clsx } from "clsx"
import type { ReactNode } from "react"
import { Icon, type IconName } from "../../primitives/icon/icon"
import styles from "./status-badge.module.css"

export type StatusTone = "neutral" | "success" | "warning" | "danger"

export interface StatusBadgeProps {
  readonly tone?: StatusTone
  readonly children: ReactNode
  readonly className?: string | undefined
}

export const STATUS_ICONS: Readonly<Record<StatusTone, IconName>> = {
  neutral: "info",
  success: "success",
  warning: "alert",
  danger: "alert",
}

const TONE_CLASS: Readonly<Record<StatusTone, string | undefined>> = {
  neutral: styles.neutral,
  success: styles.success,
  warning: styles.warning,
  danger: styles.danger,
}

export function StatusBadge({ tone = "neutral", children, className }: StatusBadgeProps) {
  return (
    <span className={clsx(styles.badge, TONE_CLASS[tone], className)}>
      <Icon name={STATUS_ICONS[tone]} size="sm" />
      <span>{children}</span>
    </span>
  )
}
