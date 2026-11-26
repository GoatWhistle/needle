import { clsx } from "clsx"
import { type InputHTMLAttributes, type ReactNode, type Ref, useId } from "react"
import { Icon } from "../../primitives/icon/icon"
import styles from "./checkbox.module.css"

export interface CheckboxProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "type" | "children"> {
  readonly label: ReactNode
  readonly description?: ReactNode
  readonly ref?: Ref<HTMLInputElement>
}

export function Checkbox({ label, description, className, id, ...input }: CheckboxProps) {
  const generatedId = useId()
  const controlId = id ?? generatedId
  const descriptionId = description ? `${controlId}-description` : undefined
  return (
    <label
      className={clsx(styles.checkbox, className)}
      data-disabled={input.disabled}
      htmlFor={controlId}
    >
      <input
        {...input}
        id={controlId}
        type="checkbox"
        className={styles.input}
        aria-describedby={
          [input["aria-describedby"], descriptionId].filter(Boolean).join(" ") || undefined
        }
      />
      <span className={styles.box} aria-hidden="true">
        <Icon name="check" size="sm" />
      </span>
      <span className={styles.content}>
        <span>{label}</span>
        {description ? (
          <span id={descriptionId} className={styles.description}>
            {description}
          </span>
        ) : null}
      </span>
    </label>
  )
}
