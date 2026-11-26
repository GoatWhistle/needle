import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Disclosure, Segmented } from "@/shared/ui"
import { Study } from "../study"
import { CataloguePlan, type Size, VIEWPORTS } from "./catalogue-plan"
import styles from "./responsive-study.module.css"

const SCREENS = Object.keys(VIEWPORTS) as Size[]

export function ResponsiveStudy() {
  const { t } = useTranslation()
  const [size, setSize] = useState<Size>("phone")

  return (
    <Study id="responsive" title={t("responsive:title")} description={t("responsive:intro")}>
      <div className={styles.tools}>
        <Segmented
          label={t("responsive:width")}
          value={size}
          onChange={setSize}
          options={SCREENS.map((value) => ({
            value,
            label: t("responsive:viewport", { width: VIEWPORTS[value] }),
            short: String(VIEWPORTS[value]),
          }))}
          display="short"
        />
        <p className={styles.device} aria-live="polite">
          {t("responsive:deviceStatus", {
            device: t(`responsive:device.${size}`),
            width: VIEWPORTS[size],
          })}
        </p>
      </div>
      <CataloguePlan size={size} />
      <div className={styles.rules}>
        <dl className={styles.spec}>
          {(["layout", "search", "compare"] as const).map((rule) => (
            <div key={rule} className={styles.rule}>
              <dt>{t(`responsive:rules.${rule}`)}</dt>
              <dd>{t(`responsive:behavior.${size}.${rule}`)}</dd>
            </div>
          ))}
        </dl>
        <Disclosure label={t("responsive:stateTitle")}>
          <dl className={styles.spec}>
            {(
              ["exact", "alternative", "unavailable", "photo", "loading", "empty", "error"] as const
            ).map((state) => (
              <div className={styles.rule} key={state}>
                <dt>{t(`responsive:states.${state}.name`)}</dt>
                <dd>{t(`responsive:states.${state}.behavior`)}</dd>
              </div>
            ))}
          </dl>
        </Disclosure>
      </div>
    </Study>
  )
}
