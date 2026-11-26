import type { MeterHTMLAttributes } from "react"
import styles from "./meter.module.css"

export function Meter(props: MeterHTMLAttributes<HTMLMeterElement>) {
  return <meter {...props} className={styles.meter} />
}
