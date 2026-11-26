import { type KeyboardEvent, useId, useState } from "react"
import { Button } from "../../primitives/button/button"
import { TextField } from "../text-field/text-field"
import styles from "./search-combobox.module.css"

function nextOption(key: string, active: number, count: number) {
  if (key === "Home") return 0
  if (key === "End") return count - 1
  if (key === "ArrowDown") return (active + 1) % count
  if (key === "ArrowUp") return active <= 0 ? count - 1 : active - 1
  return null
}

interface Props {
  value: string
  label: string
  placeholder: string
  listLabel: string
  submitLabel: string
  pending: boolean
  maxLength: number
  open: boolean
  onOpen: (value: boolean) => void
  onChange: (value: string) => void
  onSearch: (query: string) => void
  options: readonly { id: number; name: string; vendor: string; detail: string }[]
}
export function SearchCombobox({
  value,
  label,
  placeholder,
  listLabel,
  submitLabel,
  pending,
  maxLength,
  open,
  onOpen,
  onChange,
  onSearch,
  options,
}: Props) {
  const id = useId()
  const [active, setActive] = useState(-1)
  const term = value.trim()
  const visible = open && options.length > 0
  function submit(query: string) {
    if (!query.trim() || pending) return
    onOpen(false)
    setActive(-1)
    onSearch(query.trim())
  }
  function navigate(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      onOpen(false)
      setActive(-1)
      return
    }
    if (!open && ["ArrowDown", "ArrowUp"].includes(event.key)) onOpen(true)
    if (!options.length || (!visible && !["ArrowDown", "ArrowUp"].includes(event.key))) return
    const next = nextOption(event.key, active, options.length)
    if (next !== null) {
      event.preventDefault()
      setActive(next)
    }
  }
  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        submit((visible && options[active]?.name) || value)
      }}
      onBlur={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) {
          onOpen(false)
          setActive(-1)
        }
      }}
    >
      <div className={styles.controls}>
        <TextField
          label={label}
          placeholder={placeholder}
          prefix="search"
          role="combobox"
          autoComplete="off"
          aria-autocomplete="list"
          aria-expanded={visible}
          aria-controls={id}
          aria-activedescendant={visible && active >= 0 ? id + active : undefined}
          value={value}
          maxLength={maxLength}
          onFocus={() => onOpen(true)}
          onKeyDown={navigate}
          onChange={(event) => {
            onChange(event.target.value)
            onOpen(true)
            setActive(-1)
          }}
        />
        <Button type="submit" pending={pending} disabled={!term}>
          {submitLabel}
        </Button>
      </div>
      <div
        id={id}
        role="listbox"
        aria-label={listLabel}
        hidden={!visible}
        className={styles.options}
      >
        {visible &&
          options.map((p, i) => (
            <div
              tabIndex={-1}
              role="option"
              id={id + i}
              aria-selected={i === active}
              key={p.id}
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => submit(p.name)}
              onKeyDown={(event) => {
                if (event.key === "Enter") submit(p.name)
              }}
            >
              <span className={styles.identity} lang="ru">
                <span>{p.name}</span>
                {p.vendor && <span className={styles.vendor}>{p.vendor}</span>}
              </span>
              <strong>{p.detail}</strong>
            </div>
          ))}
      </div>
    </form>
  )
}
