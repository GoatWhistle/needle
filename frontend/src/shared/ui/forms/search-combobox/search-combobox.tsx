import {
  type KeyboardEvent,
  type ReactNode,
  type Ref,
  useEffect,
  useId,
  useImperativeHandle,
  useRef,
  useState,
} from "react"
import { useInputModality, useLatched, usePresence, useReducedMotion } from "../../../motion"
import { Button } from "../../primitives/button/button"
import { Icon } from "../../primitives/icon/icon"
import { TextField } from "../text-field/text-field"
import styles from "./search-combobox.module.css"

function nextOption(key: string, active: number, count: number) {
  if (key === "Home") return 0
  if (key === "End") return count - 1
  if (key === "ArrowDown") return (active + 1) % count
  if (key === "ArrowUp") return active <= 0 ? count - 1 : active - 1
  return null
}

export interface SearchComboboxHandle {
  readonly submitQuery: (query: string) => void
}

interface Props {
  readonly endSlot?: ReactNode
  readonly ref?: Ref<SearchComboboxHandle> | undefined
  value: string
  label: string
  placeholder: string
  listLabel: string
  submitLabel: string
  clearLabel?: string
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
  clearLabel,
  pending,
  maxLength,
  open,
  onOpen,
  onChange,
  onSearch,
  options,
  endSlot,
  ref,
}: Props) {
  const id = useId()
  const formRef = useRef<HTMLFormElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const listRef = useRef<HTMLDivElement>(null)
  const slotRef = useRef<HTMLDivElement>(null)
  const [active, setActive] = useState(-1)
  const visible = open && options.length > 0
  const input = useInputModality()
  const instant = useReducedMotion() || input.instant || (open && !options.length)
  const presence = usePresence(visible, "--dur-fast-exit", instant)
  const shown = useLatched(options, visible)
  useEffect(() => {
    if (!open) return
    function dismiss(event: PointerEvent) {
      if (event.target instanceof Node && !formRef.current?.contains(event.target)) {
        input.onPointerDown()
        onOpen(false)
        setActive(-1)
      }
    }
    document.addEventListener("pointerdown", dismiss, true)
    return () => document.removeEventListener("pointerdown", dismiss, true)
  }, [open, onOpen, input.onPointerDown])
  useEffect(() => {
    const list = listRef.current
    const item = list?.children[active]
    if (!visible || !list || !item) return
    const bounds = item.getBoundingClientRect()
    const panel = list.getBoundingClientRect()
    if (bounds.bottom > panel.bottom) list.scrollTop += bounds.bottom - panel.bottom
    if (bounds.top < panel.top) list.scrollTop -= panel.top - bounds.top
  }, [visible, active])
  function closeOptions() {
    onOpen(false)
    setActive(-1)
  }
  function closeOptionsForSlot(target: EventTarget) {
    if (target instanceof Node && slotRef.current?.contains(target)) closeOptions()
  }
  function submit(query: string, fromSlot = false) {
    if (pending && !fromSlot) return
    if (!query.trim()) {
      inputRef.current?.focus()
      return
    }
    if (fromSlot) {
      onChange(query.trim())
      inputRef.current?.focus({ preventScroll: true })
    }
    closeOptions()
    onSearch(query.trim())
  }
  useImperativeHandle(ref, () => ({
    submitQuery: (query) => submit(query.trim().slice(0, maxLength), true),
  }))
  function navigate(event: KeyboardEvent<HTMLInputElement>) {
    if (event.nativeEvent.isComposing) return
    if (event.key === "Escape" && open) {
      event.preventDefault()
      onOpen(false)
      setActive(-1)
      return
    }
    const arrow = ["ArrowDown", "ArrowUp"].includes(event.key)
    if (!open && arrow) onOpen(true)
    if (!options.length || (!visible && !arrow)) return
    const next = nextOption(event.key, active, options.length)
    if (next !== null) {
      event.preventDefault()
      setActive(next)
    }
  }
  return (
    <form
      ref={formRef}
      className={styles.form}
      data-instant={instant}
      onKeyDownCapture={input.onKeyDown}
      onFocusCapture={(event) => closeOptionsForSlot(event.target)}
      onPointerDownCapture={(event) => {
        input.onPointerDown()
        closeOptionsForSlot(event.target)
      }}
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
          hideLabel
          ref={inputRef}
          className={styles.inputBox}
          label={label}
          placeholder={placeholder}
          role="combobox"
          autoComplete="off"
          aria-autocomplete="list"
          aria-expanded={visible}
          aria-controls={id}
          aria-activedescendant={visible && options[active] ? id + active : undefined}
          value={value}
          maxLength={maxLength}
          onFocus={() => onOpen(true)}
          onClick={() => onOpen(true)}
          onKeyDown={navigate}
          onChange={(event) => {
            onChange(event.target.value)
            onOpen(true)
            setActive(-1)
          }}
        />
        {clearLabel && value && (
          <Button
            variant="ghost"
            className={styles.clear}
            aria-label={clearLabel}
            onClick={() => {
              onChange("")
              setActive(-1)
              inputRef.current?.focus()
              onOpen(false)
            }}
          >
            <Icon name="close" size="sm" />
          </Button>
        )}
        {endSlot && <div ref={slotRef}>{endSlot}</div>}
        <Button type="submit" aria-label={submitLabel} pending={pending} className={styles.submit}>
          <Icon name="search" size="sm" />
        </Button>
      </div>
      <div
        ref={listRef}
        id={id}
        role="listbox"
        aria-label={listLabel}
        hidden={!presence.mounted}
        inert={!visible}
        aria-hidden={!visible}
        data-state={presence.state}
        data-instant={instant}
        onTransitionEnd={presence.onTransitionEnd}
        className={styles.options}
      >
        {presence.mounted &&
          shown.map((p, i) => (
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
