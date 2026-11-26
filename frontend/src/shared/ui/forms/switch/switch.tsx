import { clsx } from "clsx"
import { type InputHTMLAttributes, type ReactNode, useId } from "react"
import styles from "./switch.module.css"

export interface SwitchProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "children" | "role"> {
  readonly label: ReactNode
  readonly checked: boolean
}

export function Switch({ label, id, className, ...input }: SwitchProps) {
  const generatedId = useId()
  return (
    <label
      className={clsx(styles.switch, className)}
      data-disabled={input.disabled}
      htmlFor={id ?? generatedId}
    >
      <input
        {...input}
        type="checkbox"
        role="switch"
        aria-checked={input.checked}
        id={id ?? generatedId}
        className={styles.input}
      />
      <span className={styles.track} aria-hidden="true">
        <span className={styles.thumb} />
      </span>
      <span>{label}</span>
    </label>
  )
}
