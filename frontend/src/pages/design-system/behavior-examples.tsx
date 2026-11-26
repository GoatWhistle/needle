import { LocaleSwitch } from "@/features/locale-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import { useTranslation } from "@/shared/i18n"
import { useReducedMotion } from "@/shared/motion"
import { ScrollArea, SectionHeader, TextField } from "@/shared/ui"
import styles from "./behavior-examples.module.css"
import { MotionLab } from "./shape-motion/motion-lab"
import { TimingSpecimen } from "./shape-motion/timing-specimen"
import { Study } from "./study"
import { useTokenValues } from "./token-values"

const BROWSER_TOKENS = [
  "--scrollbar-size",
  "--scrollbar-gutter",
  "--focus-ring-width",
  "--focus-ring-offset",
] as const

export function BehaviorExamples() {
  const { t } = useTranslation()
  const values = useTokenValues(BROWSER_TOKENS)
  const reduced = useReducedMotion()
  const scrollItems = [
    t("design:measure.filters"),
    t("design:measure.results"),
    t("design:exact"),
    t("design:alternative"),
    t("design:unavailable"),
    t("design:chapters.commerce"),
  ]
  return (
    <>
      <Study
        id="motion"
        title={t("design:chapters.motion")}
        description={t("design:behavior.motionHint")}
      >
        <div className={styles.showcase}>
          <SectionHeader
            as="h3"
            id="appearance"
            title={t("design:motionLab.preferences")}
            description={t("design:motionLab.prefsHint")}
          />
          <div className={styles.controls}>
            <ThemeSwitch />
            <LocaleSwitch />
          </div>
          <p className={styles.explainer} role="status">
            {t(reduced ? "design:behavior.reduced" : "design:behavior.standard")}
          </p>
        </div>
        <MotionLab />
        <TimingSpecimen />
      </Study>
      <Study
        id="browser"
        title={t("design:chapters.browser")}
        description={t("design:behavior.browserHint")}
      >
        <div className={styles.scrolls}>
          <ScrollArea label={t("design:behavior.vertical")} className={styles.vertical}>
            <ul className={styles.items}>
              {scrollItems.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </ScrollArea>
          <ScrollArea
            label={t("design:behavior.horizontal")}
            axis="inline"
            className={styles.horizontal}
          >
            <ul className={styles.items}>
              {scrollItems.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </ScrollArea>
        </div>
        <TextField
          label={t("design:behavior.selection")}
          defaultValue={t("design:type.specimen")}
        />
        <dl className={styles.readout}>
          {BROWSER_TOKENS.map((token) => (
            <div key={token} className={styles.row}>
              <dt>
                <code>{token}</code>
              </dt>
              <dd>{values.get(token)}</dd>
            </div>
          ))}
        </dl>
      </Study>
    </>
  )
}
