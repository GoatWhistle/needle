import { useEffect, useId, useRef, useState } from "react"
import { useSearchParams } from "react-router"
import { BuyerProfile, buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { ModelModeSwitch } from "@/features/model-mode/model-mode-switch"
import { useTranslation } from "@/shared/i18n"
import { Button, Card } from "@/shared/ui"
import styles from "./app-header.module.css"

export function DemoMenu() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  const [open, setOpen] = useState(false)
  const container = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  const panel = useId()
  useEffect(() => {
    if (!open) return
    function dismiss(event: Event) {
      if (event.target instanceof Node && !container.current?.contains(event.target)) {
        setOpen(false)
      }
    }
    function dismissOnEscape(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.defaultPrevented) {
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
  }, [open])

  function changeProfile(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }

  return (
    <div className={styles.demo} ref={container}>
      <Button
        variant="secondary"
        size="compact"
        ref={trigger}
        aria-expanded={open}
        aria-controls={panel}
        onClick={() => setOpen(!open)}
      >
        {t("common:shell.demo")}
      </Button>
      <div className={styles.demoPanel} id={panel} hidden={!open}>
        {open && (
          <Card as="div">
            <BuyerProfile value={buyerProfileId(params)} onChange={changeProfile} />
            <div className={styles.demoModel}>
              <ModelModeSwitch />
            </div>
          </Card>
        )}
      </div>
    </div>
  )
}
