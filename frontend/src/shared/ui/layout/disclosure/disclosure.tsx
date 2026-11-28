import { type ReactNode, useId, useState } from "react"
import { useInputModality, usePresence, useReducedMotion } from "../../../motion"
import { Button } from "../../primitives/button/button"
import styles from "./disclosure.module.css"

export interface DisclosureProps {
  readonly label: ReactNode
  readonly appearance?: "button" | "row"
  readonly lazy?: boolean
  readonly openInitially?: boolean
  readonly closeLabel?: ReactNode
  readonly children: ReactNode
}

export function Disclosure({
  label,
  closeLabel = label,
  appearance = "button",
  lazy = false,
  openInitially = false,
  children,
}: DisclosureProps) {
  const id = useId()
  const [open, setOpen] = useState(openInitially)
  const input = useInputModality()
  const instant = useReducedMotion() || input.instant
  const presence = usePresence(open, "--dur-fast-exit", instant)
  return (
    <div className={styles.disclosure} data-appearance={appearance}>
      <Button
        variant={appearance === "row" ? "ghost" : "secondary"}
        icon={appearance === "row" ? "arrow-down-right" : "info"}
        aria-controls={id}
        aria-expanded={open}
        onKeyDown={input.onKeyDown}
        onPointerDown={input.onPointerDown}
        onClick={() => setOpen(!open)}
      >
        {open ? closeLabel : label}
      </Button>
      <div
        id={id}
        hidden={!presence.mounted}
        inert={!open}
        className={styles.panel}
        data-instant={instant}
        data-state={presence.state}
        onTransitionEnd={(event) => {
          if (event.propertyName === "clip-path") presence.onTransitionEnd(event)
        }}
      >
        {(!lazy || presence.mounted) && children}
      </div>
    </div>
  )
}
