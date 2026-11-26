import { useId } from "react"
import { useFormatters } from "@/shared/i18n"
import styles from "./progress-bar.module.css"

export interface ProgressBarProps {
  readonly label: string
  readonly fraction?: number
}

export function ProgressBar({ label, fraction }: ProgressBarProps) {
  const id = useId()
  const { percent } = useFormatters()
  const value =
    fraction !== undefined && Number.isFinite(fraction)
      ? Math.min(1, Math.max(0, fraction))
      : undefined
  return (
    <div className={styles.progress}>
      <label className={styles.caption} htmlFor={id}>
        {label}
        {value !== undefined && <span aria-hidden="true">{percent(value)}</span>}
      </label>
      <progress id={id} className="visually-hidden" max={1} value={value} />
      <div className={styles.track} aria-hidden="true">
        <span
          className={styles.fill}
          data-indeterminate={value === undefined}
          style={value === undefined ? undefined : { transform: `scaleX(${value})` }}
        />
      </div>
    </div>
  )
}
