import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Button, CloseButton, Segmented } from "@/shared/ui"
import styles from "./button-examples.module.css"
import { Study } from "./study"

export function ButtonExamples() {
  const { t } = useTranslation()
  const [choice, setChoice] = useState<"match" | "price">("match")
  const [action, setAction] = useState("")
  return (
    <Study id="buttons" title={t("design:chapters.buttons")} description={t("design:buttons.hint")}>
      <div className={styles.row}>
        <Button icon="search" onClick={() => setAction(t("design:buttons.primary"))}>
          {t("design:buttons.primary")}
        </Button>
        <Button
          variant="secondary"
          icon="info"
          onClick={() => setAction(t("design:buttons.secondary"))}
        >
          {t("design:buttons.secondary")}
        </Button>
        <Button variant="ghost" icon="refresh" onClick={() => setAction(t("design:buttons.ghost"))}>
          {t("design:buttons.ghost")}
        </Button>
        <Button
          variant="secondary"
          size="compact"
          onClick={() => setAction(t("design:buttons.compact"))}
        >
          {t("design:buttons.compact")}
        </Button>
        <Button pending>{t("design:buttons.pending")}</Button>
        <Button disabled>{t("design:buttons.disabled")}</Button>
        <CloseButton label={t("design:close")} onClick={() => setAction(t("design:close"))} />
      </div>
      <div className={styles.row}>
        <Segmented
          label={t("design:buttons.sort")}
          value={choice}
          onChange={setChoice}
          options={[
            { value: "match", label: t("design:buttons.match") },
            { value: "price", label: t("design:buttons.price") },
          ]}
        />
        <p className={styles.status} role="status">
          {action}
        </p>
      </div>
    </Study>
  )
}
