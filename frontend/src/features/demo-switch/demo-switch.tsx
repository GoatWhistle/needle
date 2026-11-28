import { useId } from "react"
import { setDemoLayer, useDemoLayer } from "@/shared/demo-layer"
import { useTranslation } from "@/shared/i18n"
import { Switch } from "@/shared/ui"
import styles from "./demo-switch.module.css"

export function DemoSwitch() {
  const { t } = useTranslation()
  const enabled = useDemoLayer()
  const hint = useId()
  return (
    <Switch
      aria-label={t("common:demo.label")}
      aria-describedby={hint}
      label={
        <span className={styles.label}>
          <span>{t("common:demo.label")}</span>
          <span className={styles.hint} id={hint}>
            {t("common:demo.hint")}
          </span>
        </span>
      }
      checked={enabled}
      onChange={(event) => setDemoLayer(event.currentTarget.checked)}
    />
  )
}
