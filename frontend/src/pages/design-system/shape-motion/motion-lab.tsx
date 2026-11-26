import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Swap } from "@/shared/motion"
import {
  Button,
  Dialog,
  Disclosure,
  SectionHeader,
  StatusBadge,
  Switch,
  TextField,
} from "@/shared/ui"
import { useTokenValues } from "../token-values"
import styles from "./motion-lab.module.css"
import { SavedExample } from "./saved-example"

const TIMING = ["--dur-fast", "--dur-fast-exit", "--dur-base", "--dur-exit", "--ease-out"] as const

export function MotionLab() {
  const { t } = useTranslation()
  const [restricted, setRestricted] = useState(true)
  const [open, setOpen] = useState(false)
  const [saved, setSaved] = useState<string | null>(null)
  const [draft, setDraft] = useState("")
  const values = useTokenValues(TIMING)
  const condition = saved ?? t("design:motionLab.exampleQuery")
  return (
    <div className={styles.lab}>
      <SavedExample />
      <div className={styles.experiment}>
        <div className={styles.annotation}>
          <SectionHeader
            as="h3"
            id="motion-conditions"
            title={t("design:motionLab.conditions")}
            description={t("design:motionLab.conditionsHint")}
          />
          <code>{`${values.get("--dur-fast-exit")} / ${values.get("--dur-fast")}`}</code>
        </div>
        <div className={styles.conditionStage}>
          <Switch
            label={t("design:motionLab.keepCondition")}
            checked={restricted}
            onChange={(event) => setRestricted(event.currentTarget.checked)}
          />
          <div className={styles.result} role="status" aria-live="polite">
            <Swap swapKey={String(restricted)} as="div">
              <div className={styles.resultContent}>
                <StatusBadge tone={restricted ? "warning" : "success"}>
                  {t(restricted ? "design:alternative" : "design:exact")}
                </StatusBadge>
                <p>{t(restricted ? "design:motionLab.restricted" : "design:motionLab.relaxed")}</p>
              </div>
            </Swap>
          </div>
          <p className={styles.footnote}>{t("design:motionLab.local")}</p>
        </div>
      </div>
      <div className={styles.experiment}>
        <div className={styles.annotation}>
          <SectionHeader
            as="h3"
            id="motion-disclosure"
            title={t("design:motionLab.disclosure")}
            description={t("design:motionLab.disclosureHint")}
          />
          <code>{`${values.get("--dur-fast")} / ${values.get("--dur-fast-exit")}`}</code>
        </div>
        <div className={styles.detailStage}>
          <Disclosure label={t("design:motionLab.show")} closeLabel={t("design:motionLab.hide")}>
            <p>{t("design:motionLab.detail")}</p>
          </Disclosure>
        </div>
      </div>
      <div className={styles.experiment}>
        <div className={styles.annotation}>
          <SectionHeader
            as="h3"
            id="motion-overlay"
            title={t("design:motionLab.overlay")}
            description={t("design:motionLab.overlayHint")}
          />
          <code>{`${values.get("--dur-base")} / ${values.get("--dur-exit")}`}</code>
        </div>
        <div className={styles.overlayStage}>
          <output aria-live="polite">{condition}</output>
          <Button
            icon="info"
            variant="primary"
            onClick={() => {
              setDraft(condition)
              setOpen(true)
            }}
          >
            {t("design:motionLab.open")}
          </Button>
        </div>
      </div>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title={t("design:motionLab.dialogTitle")}
        description={t("design:motionLab.dialogHint")}
        closeLabel={t("design:close")}
        actions={
          <Button
            icon="check"
            disabled={!draft.trim()}
            onClick={() => {
              setSaved(draft.trim())
              setOpen(false)
            }}
          >
            {t("design:done")}
          </Button>
        }
      >
        <TextField
          label={t("design:query")}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
        />
      </Dialog>
    </div>
  )
}
