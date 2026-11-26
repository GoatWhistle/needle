import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Button, Card, RadioGroup, SectionHeader, TextField } from "@/shared/ui"
import { tokenVar, useTokenValues } from "../token-values"
import styles from "./radius-lab.module.css"

const STYLES = [
  ["--radius-sm", "compact"],
  ["--radius-md", "field"],
  ["--radius-lg", "card"],
  ["--radius-xl", "dialog"],
  ["--radius-pill", "pill"],
] as const
const RADII = STYLES.map(([token]) => token)
type Radius = (typeof RADII)[number]

export function RadiusLab() {
  const { t } = useTranslation()
  const [radius, setRadius] = useState<Radius>("--radius-lg")
  const values = useTokenValues(RADII)
  return (
    <div className={styles.lab}>
      <SectionHeader
        as="h3"
        id="radius-lab"
        title={t("design:shape.title")}
        description={t("design:shape.hint")}
      />
      <RadioGroup
        label={t("design:shape.radius")}
        value={radius}
        onChange={setRadius}
        options={STYLES.map(([token, use]) => ({
          value: token,
          label: t(`design:measure.${use}`),
          content: (
            <span className={styles.swatch}>
              <span
                aria-hidden="true"
                className={styles.outline}
                style={{ borderRadius: tokenVar(token) }}
              />
              <code>{token}</code>
              <span>
                {token === "--radius-pill" ? t("design:measure.fullCurve") : values.get(token)}
              </span>
            </span>
          ),
        }))}
      />
      <Card as="div" className={styles.stage}>
        <div className={styles.picture} style={{ borderRadius: tokenVar(radius) }}>
          <img
            src="/design/optical-disc.webp"
            width={1440}
            height={960}
            loading="lazy"
            alt={t("design:cover.alt")}
          />
        </div>
        <div className={styles.controls}>
          <strong>{t("design:shape.sample")}</strong>
          <p>{t("design:shape.sampleHint")}</p>
          <TextField
            label={t("design:shape.query")}
            placeholder={t("design:motionLab.exampleQuery")}
            prefix="search"
          />
          <output className={styles.current} aria-live="polite">
            {radius} <span>{values.get(radius)}</span>
          </output>
          <Button
            variant="secondary"
            icon="retry"
            disabled={radius === "--radius-lg"}
            onClick={() => setRadius("--radius-lg")}
          >
            {t("design:shape.restore")}
          </Button>
        </div>
      </Card>
      <p className={styles.note}>{t("design:shape.rule")}</p>
    </div>
  )
}
