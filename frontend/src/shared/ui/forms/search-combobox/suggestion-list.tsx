import type { ReactNode } from "react"
import styles from "./search-combobox.module.css"

export interface Suggestion {
  readonly id: number
  readonly name: string
  readonly vendor: string
  readonly detail: string
  readonly media?: ReactNode
}

interface SuggestionListProps {
  readonly id: string
  readonly label: string
  readonly options: readonly Suggestion[]
  readonly active: number
  readonly onChoose: (name: string) => void
}

export function SuggestionList({ id, label, options, active, onChoose }: SuggestionListProps) {
  return (
    <div id={id} role="listbox" aria-label={label} className={styles.options}>
      {options.map((option, index) => (
        <div
          tabIndex={-1}
          role="option"
          id={id + index}
          aria-selected={index === active}
          key={option.id}
          onMouseDown={(event) => event.preventDefault()}
          onClick={() => onChoose(option.name)}
          onKeyDown={(event) => {
            if (event.key === "Enter") onChoose(option.name)
          }}
        >
          <span className={styles.media} aria-hidden="true">
            {option.media}
          </span>
          <span className={styles.identity} lang="ru">
            <span className={styles.optionName} title={option.name}>
              {option.name}
            </span>
            {option.vendor && (
              <span className={styles.vendor} title={option.vendor}>
                {option.vendor}
              </span>
            )}
          </span>
          <strong>{option.detail}</strong>
        </div>
      ))}
    </div>
  )
}
