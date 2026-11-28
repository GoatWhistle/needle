import { useEffect, useId, useRef, useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { useInputModality, usePresence, useReducedMotion } from "@/shared/motion"
import { Button, Card, ScrollArea } from "@/shared/ui"
import styles from "./store-menu.module.css"
import { StoreMenuBody } from "./store-menu-body"

export function StoreMenu({ catalog }: { readonly catalog: string | null }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const input = useInputModality()
  const instant = useReducedMotion() || input.instant
  const presence = usePresence(open, "--dur-fast-exit", instant)
  const container = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const panel = useId()
  useEffect(() => {
    if (!open) return
    function dismiss(event: Event) {
      if (event.target instanceof Node && !container.current?.contains(event.target)) {
        if (event.type === "pointerdown") input.onPointerDown()
        setOpen(false)
      }
    }
    function dismissOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.defaultPrevented) {
        input.onKeyDown()
        event.preventDefault()
        setOpen(false)
        trigger.current?.focus()
      }
    }
    document.addEventListener("keydown", dismissOnEscape)
    document.addEventListener("pointerdown", dismiss)
    document.addEventListener("focusin", dismiss)
    return () => {
      document.removeEventListener("keydown", dismissOnEscape)
      document.removeEventListener("pointerdown", dismiss)
      document.removeEventListener("focusin", dismiss)
    }
  }, [open, input.onPointerDown, input.onKeyDown])

  return (
    <div
      className={styles.menu}
      data-store-menu
      ref={container}
      data-instant={instant}
      onKeyDownCapture={input.onKeyDown}
      onPointerDownCapture={input.onPointerDown}
    >
      <Button
        variant="ghost"
        icon={open ? "close" : "menu"}
        className={styles.trigger}
        aria-label={t("common:shell.menu")}
        ref={trigger}
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen(!open)}
      >
        {t("common:shell.menu")}
      </Button>
      <div
        className={styles.panel}
        id={panel}
        hidden={!presence.mounted}
        inert={!open}
        aria-hidden={!open}
        data-instant={instant}
        data-state={presence.state}
        onTransitionEnd={presence.onTransitionEnd}
      >
        {presence.mounted && (
          <ScrollArea label={t("common:shell.menu")} className={styles.body}>
            <Card as="div">
              <StoreMenuBody catalog={catalog} onNavigate={() => setOpen(false)} />
            </Card>
          </ScrollArea>
        )}
      </div>
    </div>
  )
}
