import { clsx } from "clsx"
import type { MeterHTMLAttributes } from "react"
import styles from "./meter.module.css"

export function Meter({ className, ...props }: MeterHTMLAttributes<HTMLMeterElement>) {
  return <meter {...props} className={clsx(styles.meter, className)} />
}
