import { useTranslation } from "@/shared/i18n"
import { Card } from "@/shared/ui"
import styles from "./measurements.module.css"
import { RadiusLab } from "./shape-motion/radius-lab"
import { Study } from "./study"
import { type SpecimenToken, tokenVar, useTokenValues } from "./token-values"

const SPACE = [
  "--space-2",
  "--space-4",
  "--space-8",
  "--space-12",
  "--space-16",
  "--space-20",
  "--space-24",
  "--space-32",
  "--space-40",
  "--space-48",
  "--space-64",
  "--space-80",
] as const
const GUTTERS = [
  "--space-page",
  "--space-page-wide",
  "--space-section",
  "--space-card",
  "--space-element",
] as const
const ELEVATION = ["--shadow-ring", "--shadow-control", "--shadow-card", "--shadow-float"] as const
const LINE = [
  "--hairline",
  "--focus-ring-width",
  "--focus-ring-offset",
  "--target-min",
  "--control-height",
  "--control-height-compact",
] as const
const BREAKPOINTS = ["30rem", "48rem", "64rem", "75rem", "90rem", "120rem"] as const
const TOKENS: readonly SpecimenToken[] = [...SPACE, ...GUTTERS, ...LINE]

export function Measurements() {
  const { t } = useTranslation()
  const values = useTokenValues(TOKENS)
  const shadowUses = [
    t("design:measure.line"),
    t("design:measure.control"),
    t("design:measure.raised"),
    t("design:measure.overlay"),
  ]
  return (
    <Study id="layout" title={t("design:chapters.layout")} description={t("design:measure.hint")}>
      <RadiusLab />
      <div className={styles.pair}>
        <div>
          <p className={styles.label}>{t("design:measure.spacing")}</p>
          <dl className={styles.scale}>
            {SPACE.map((token) => (
              <div key={token} className={styles.step}>
                <dt>
                  <code>{token}</code>
                </dt>
                <dd>{values.get(token)}</dd>
                <dd>
                  <span
                    aria-hidden="true"
                    className={styles.bar}
                    style={{ inlineSize: tokenVar(token) }}
                  />
                </dd>
              </div>
            ))}
          </dl>
        </div>
        <div className={styles.dimensions}>
          <div>
            <p className={styles.label}>{t("design:measure.gutters")}</p>
            <dl className={styles.readout}>
              {GUTTERS.map((token) => (
                <div key={token}>
                  <dt>
                    <code>{token}</code>
                  </dt>
                  <dd>{values.get(token)}</dd>
                </div>
              ))}
            </dl>
          </div>
          <div>
            <p className={styles.label}>{t("design:measure.targets")}</p>
            <dl className={styles.readout}>
              {LINE.map((token) => (
                <div key={token}>
                  <dt>
                    <code>{token}</code>
                  </dt>
                  <dd>{values.get(token)}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
      <div className={styles.dimensions}>
        <p className={styles.label}>{t("design:measure.elevation")}</p>
        <ul className={styles.tiles}>
          {ELEVATION.map((token, index) => (
            <li key={token} className={styles.tile}>
              <Card as="div" className={styles.shape} style={{ boxShadow: tokenVar(token) }}>
                <strong>{shadowUses[index]}</strong>
                <span>{t("design:shape.depthHint")}</span>
              </Card>
              <code>{token}</code>
            </li>
          ))}
        </ul>
      </div>
      <div className={styles.layout}>
        <p className={styles.label}>{t("design:measure.layout")}</p>
        <div className={styles.diagram}>
          <span>{t("design:measure.filters")}</span>
          <span>{t("design:measure.results")}</span>
        </div>
        <p className={styles.note}>{t("design:measure.breakpointHint")}</p>
        <ul className={styles.breakpoints}>
          {BREAKPOINTS.map((breakpoint) => (
            <li key={breakpoint}>
              <code>{breakpoint}</code>
            </li>
          ))}
        </ul>
      </div>
    </Study>
  )
}
