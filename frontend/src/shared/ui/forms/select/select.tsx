import { createElement, useId, useLayoutEffect, useRef } from "react"
import { Field } from "../field/field"
import "./option-list.js"
import "./picker.js"
import styles from "./select.module.css"

interface SelectOption {
  readonly value: string
  readonly label: string
}

interface SelectProps {
  readonly hideLabel?: boolean
  readonly label: string
  readonly options: readonly SelectOption[]
  readonly value: string
  readonly onChange: (value: string) => void
  readonly disabled?: boolean
}

export function Select({ label, hideLabel, options, value, onChange, disabled }: SelectProps) {
  const id = useId()
  const host = useRef<(HTMLElement & { refresh?: () => void }) | null>(null)
  useLayoutEffect(() => {
    if (host.current?.querySelector("select")?.value === value) host.current.refresh?.()
  }, [value])
  return (
    <Field label={label} hideLabel={hideLabel} id={`${id}-trigger`}>
      {() =>
        createElement(
          "needle-select",
          { className: styles.picker, ref: host },
          <select
            id={id}
            aria-label={label}
            value={value}
            disabled={disabled}
            onChange={(event) => onChange(event.target.value)}
          >
            {options.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>,
        )
      }
    </Field>
  )
}
