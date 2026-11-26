import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Button, SectionHeader } from "@/shared/ui"
import styles from "./motion-lab.module.css"

export function SavedExample() {
  const { t } = useTranslation()
  const [saved, setSaved] = useState(false)
  const [pointer, setPointer] = useState(false)
  return (
    <div className={styles.experiment}>
      <SectionHeader as="h3" id="motion-saved" title={t("design:motionLab.savedHeading")} />
      <div className={styles.savedStage}>
        <Button
          variant="secondary"
          size="compact"
          icon="heart"
          data-save="licence"
          data-save-motion={pointer ? (saved ? "add" : "remove") : undefined}
          aria-pressed={saved}
          onClick={(event) => {
            setPointer(event.detail > 0)
            setSaved((current) => !current)
          }}
        >
          {t("design:motionLab.savedAction")}
        </Button>
        <output className={styles.savedCount} aria-live="polite">
          {t("design:motionLab.savedCount")}
          <span
            key={String(saved)}
            data-count-motion={pointer ? (saved ? "up" : "down") : undefined}
          >
            {Number(saved)}
          </span>
        </output>
      </div>
    </div>
  )
}
