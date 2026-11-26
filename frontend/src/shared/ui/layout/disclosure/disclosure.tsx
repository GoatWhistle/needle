import { type ReactNode, useId, useState } from "react"
import { useInputModality, usePresence, useReducedMotion } from "../../../motion"
import { Button } from "../../primitives/button/button"
import styles from "./disclosure.module.css"

export interface DisclosureProps {
  readonly label: string
  readonly lazy?: boolean
  readonly closeLabel?: string
  readonly children: ReactNode
}

export function Disclosure({ label, closeLabel = label, lazy = false, children }: DisclosureProps) {
  const id = useId()
  const [open, setOpen] = useState(false)
  const input = useInputModality()
  const instant = useReducedMotion() || input.instant
  const presence = usePresence(open, "--dur-fast-exit", instant)
  return (
    <div className={styles.disclosure}>
      <Button
        variant="secondary"
        icon="info"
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
