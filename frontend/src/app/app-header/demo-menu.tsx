import { useEffect, useId, useRef, useState } from "react"
import { Link, useSearchParams } from "react-router"
import { BuyerProfile, buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { LocaleSwitch } from "@/features/locale-switch"
import { ModelModeSwitch } from "@/features/model-mode/model-mode-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useTranslation } from "@/shared/i18n"
import { useInputModality, usePresence, useReducedMotion } from "@/shared/motion"
import { Button, Card, Icon, ScrollArea } from "@/shared/ui"
import styles from "./app-header.module.css"

export function DemoMenu() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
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

  function changeProfile(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }

  return (
    <div
      className={styles.demo}
      ref={container}
      data-instant={instant}
      onKeyDownCapture={input.onKeyDown}
      onPointerDownCapture={input.onPointerDown}
    >
      <Button
        variant="ghost"
        icon={open ? "close" : "menu"}
        className={styles.menuButton}
        aria-label={t("common:shell.demo")}
        ref={trigger}
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen(!open)}
      >
        {t("common:shell.demo")}
      </Button>
      <div
        className={styles.demoPanel}
        id={panel}
        hidden={!presence.mounted}
        inert={!open}
        aria-hidden={!open}
        data-instant={instant}
        data-state={presence.state}
        onTransitionEnd={presence.onTransitionEnd}
      >
        {presence.mounted && (
          <ScrollArea label={t("common:shell.demo")} className={styles.menuBody}>
            <Card as="div">
              <Link to="/staff" className={styles.staffLink} onClick={() => setOpen(false)}>
                <Icon name="activity-chart" size="sm" />
                {t("common:shell.staff")}
                <Icon name="arrow-right" size="sm" />
              </Link>
              <BuyerProfile value={buyerProfileId(params)} onChange={changeProfile} />
              <div className={styles.demoModel}>
                <ModelModeSwitch />
              </div>
              <div className={styles.preferences}>
                <LocaleSwitch compact />
                <ThemeSwitch compact />
              </div>
            </Card>
          </ScrollArea>
        )}
      </div>
    </div>
  )
}
