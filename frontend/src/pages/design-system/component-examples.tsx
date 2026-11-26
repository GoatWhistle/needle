import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import {
  Banner,
  Button,
  ButtonLink,
  Checkbox,
  Dialog,
  EmptyState,
  ErrorState,
  ProgressBar,
  SectionHeader,
  Select,
  Sheet,
  Skeleton,
  Spinner,
  StatusBadge,
  Switch,
  TextField,
} from "@/shared/ui"
import styles from "./component-examples.module.css"

export function ComponentExamples() {
  const { t } = useTranslation()
  const [budget, setBudget] = useState("")
  const [platform, setPlatform] = useState("")
  const [exact, setExact] = useState(false)
  const [explain, setExplain] = useState(true)
  const [applied, setApplied] = useState(false)
  const [overlay, setOverlay] = useState<"dialog" | "sheet" | null>(null)
  const [retried, setRetried] = useState(false)
  const invalidBudget = budget !== "" && !/^[1-9]\d*$/.test(budget)
  const close = () => setOverlay(null)
  return (
    <div className={styles.examples}>
      <div className={styles.workspace}>
        <section className={styles.controls} id="forms" aria-labelledby="controls-title">
          <SectionHeader
            id="controls-title"
            title={t("design:controls")}
            description={t("design:controlsHint")}
          />
          <form
            className={styles.form}
            onSubmit={(event) => {
              event.preventDefault()
              if (!invalidBudget) setApplied(true)
            }}
          >
            <TextField
              label={t("design:query")}
              placeholder={t("design:queryPlaceholder")}
              hint={t("design:queryHint")}
              prefix="search"
            />
            <TextField
              label={t("design:budget")}
              inputMode="numeric"
              value={budget}
              onChange={(event) => {
                setBudget(event.target.value)
                setApplied(false)
              }}
              placeholder={t("design:budgetPlaceholder")}
              hint={t("design:budgetHint")}
              error={invalidBudget ? t("design:budgetError") : undefined}
            />
            <Select
              label={t("design:platformSelect")}
              value={platform}
              options={[
                { value: "", label: t("design:anyPlatform") },
                ...["Windows", "Linux", "macOS"].map((value) => ({ value, label: value })),
              ]}
              onChange={(value) => {
                setPlatform(value)
                setApplied(false)
              }}
            />
            <Checkbox
              label={t("design:onlyExact")}
              checked={exact}
              onChange={(event) => setExact(event.target.checked)}
            />
            <Switch
              label={t("design:explain")}
              checked={explain}
              onChange={(event) => setExplain(event.target.checked)}
            />
            <Checkbox label={t("design:disabled")} disabled />
            <div className={styles.actions}>
              <Button type="submit" icon="check" disabled={invalidBudget}>
                {t("design:apply")}
              </Button>
            </div>
            {applied ? <Banner title={t("design:applied")} tone="success" live="polite" /> : null}
          </form>
        </section>
        <section className={styles.feedback} id="feedback" aria-labelledby="feedback-title">
          <SectionHeader id="feedback-title" title={t("design:feedback")} />
          <div className={styles.badges}>
            <StatusBadge tone="success">{t("design:exact")}</StatusBadge>
            <StatusBadge tone="warning">{t("design:alternative")}</StatusBadge>
            <StatusBadge>{t("design:unavailable")}</StatusBadge>
          </div>
          <Banner title={t("design:successTitle")} tone="success">
            {t("design:successBody")}
          </Banner>
          <Banner title={t("design:warningTitle")} tone="warning">
            {t("design:warningBody")}
          </Banner>
          <EmptyState
            icon="empty"
            title={t("design:emptyTitle")}
            description={t("design:emptyBody")}
          />
          <div className={styles.loading}>
            <Spinner label={t("design:loadingExample")} />
            <Skeleton lines={2} />
          </div>
          <div className={styles.bars}>
            <ProgressBar label={t("design:catalogueLoading")} />
            <ProgressBar label={t("design:fileProgressExample")} fraction={0.64} />
          </div>
          {retried ? (
            <Banner title={t("design:retryDone")} tone="success" live="polite" />
          ) : (
            <ErrorState
              title={t("design:errorExample")}
              description={t("design:errorHint")}
              onRetry={() => setRetried(true)}
            />
          )}
          <div className={styles.actions}>
            <ButtonLink variant="ghost" to="/design-system/example/404">
              {t("design:missingLink")}
            </ButtonLink>
          </div>
        </section>
      </div>
      <section className={styles.overlays} id="overlays" aria-labelledby="overlays-title">
        <div>
          <SectionHeader
            id="overlays-title"
            title={t("design:overlays")}
            description={t("design:overlaysHint")}
          />
        </div>
        <div className={styles.actions}>
          <Button icon="info" variant="secondary" onClick={() => setOverlay("dialog")}>
            {t("design:openDialog")}
          </Button>
          <Button icon="info" variant="secondary" onClick={() => setOverlay("sheet")}>
            {t("design:openSheet")}
          </Button>
        </div>
      </section>
      <Dialog
        open={overlay === "dialog"}
        onOpenChange={close}
        title={t("design:dialogTitle")}
        description={t("design:dialogDescription")}
        closeLabel={t("design:close")}
        actions={
          <Button icon="check" onClick={close}>
            {t("design:done")}
          </Button>
        }
      >
        <p>{t("design:dialogBody")}</p>
      </Dialog>
      <Sheet
        open={overlay === "sheet"}
        onOpenChange={close}
        title={t("design:dialogTitle")}
        closeLabel={t("design:close")}
      >
        <p>{t("design:dialogBody")}</p>
      </Sheet>
    </div>
  )
}
