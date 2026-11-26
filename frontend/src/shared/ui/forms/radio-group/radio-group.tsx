import { type ReactNode, useId } from "react"
import { useInputModality } from "../../../motion"
import styles from "./radio-group.module.css"

export interface RadioOption<T extends string> {
  readonly value: T
  readonly label: string
  readonly content?: ReactNode
}

export interface RadioGroupProps<T extends string> {
  readonly label: string
  readonly value: T
  readonly options: readonly RadioOption<T>[]
  readonly onChange: (value: T) => void
}

export function RadioGroup<T extends string>({
  label,
  value,
  options,
  onChange,
}: RadioGroupProps<T>) {
  const name = useId()
  const input = useInputModality()
  return (
    <fieldset
      className={styles.group}
      data-instant={input.instant}
      onKeyDownCapture={input.onKeyDown}
      onPointerDownCapture={input.onPointerDown}
    >
      <legend className="visually-hidden">{label}</legend>
      {options.map((option) => (
        <label key={option.value} className={styles.choice}>
          <input
            type="radio"
            name={name}
            value={option.value}
            checked={option.value === value}
            onChange={() => onChange(option.value)}
            aria-label={option.label}
          />
          <span>{option.label}</span>
          {option.content}
        </label>
      ))}
    </fieldset>
  )
}
