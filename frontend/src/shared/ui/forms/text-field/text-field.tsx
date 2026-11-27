import { clsx } from "clsx"
import type { InputHTMLAttributes, ReactNode, Ref } from "react"
import { Icon, type IconName } from "../../primitives/icon/icon"
import { Field } from "../field/field"
import styles from "./text-field.module.css"

export interface TextFieldProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "size" | "prefix"> {
  readonly label: ReactNode
  readonly hideLabel?: boolean
  readonly hint?: ReactNode
  readonly error?: ReactNode
  readonly prefix?: IconName
  readonly ref?: Ref<HTMLInputElement>
}

export function TextField({
  label,
  hideLabel,
  hint,
  error,
  prefix,
  id,
  className,
  ...input
}: TextFieldProps) {
  return (
    <Field label={label} hideLabel={hideLabel} hint={hint} error={error} {...(id ? { id } : {})}>
      {(control) => (
        <div
          className={clsx(styles.control, className)}
          data-invalid={Boolean(error)}
          data-disabled={input.disabled}
        >
          {prefix ? <Icon name={prefix} size="sm" /> : null}
          <input {...input} {...control} className={styles.input} />
        </div>
      )}
    </Field>
  )
}
