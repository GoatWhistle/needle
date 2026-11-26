import { useTranslation } from "@/shared/i18n"
import { Disclosure } from "@/shared/ui"
import styles from "./color-examples.module.css"
import { Study } from "./study"
import { type SpecimenToken, tokenVar, useTokenValues } from "./token-values"

const SURFACES = [
  ["--surface-base", "--text-primary", "base"],
  ["--surface-raised", "--text-primary", "raised"],
  ["--surface-sunken", "--text-secondary", "sunken"],
  ["--surface-overlay", "--text-primary", "overlay"],
  ["--surface-photo", "--text-on-photo", "photo"],
  ["--surface-material", "--text-on-material", "material"],
  ["--surface-inverse", "--text-inverse", "inverse"],
  ["--surface-selected", "--text-on-selected", "selected"],
  ["--action-primary", "--action-primary-text", "action"],
  ["--status-success-soft", "--status-success", "success"],
  ["--status-warning-soft", "--status-warning", "warning"],
  ["--status-danger-soft", "--status-danger", "danger"],
  ["--status-neutral-soft", "--status-neutral", "neutral"],
] as const
const INKS = [
  ["--text-on-material", "ink", "--surface-photo"],
  ["--surface-photo", "paper", "--text-on-photo"],
  ["--brand-silver", "material", "--text-on-material"],
  ["--brand-accent", "burgundy", "--text-on-selected"],
] as const
const EDGES = ["--border-subtle", "--border-control", "--focus-ring"] as const
const TOKENS: readonly SpecimenToken[] = [
  ...INKS.map(([token]) => token),
  ...EDGES,
  ...SURFACES.map(([background]) => background),
]

export function ColorExamples() {
  const { t } = useTranslation()
  const values = useTokenValues(TOKENS)
  return (
    <Study id="color" title={t("design:chapters.color")} description={t("design:color.hint")}>
      <ul className={styles.inks} aria-label={t("design:color.accents")}>
        {INKS.map(([token, name, text]) => (
          <li
            key={token}
            className={styles.ink}
            style={{ backgroundColor: tokenVar(token), color: tokenVar(text) }}
          >
            <strong>{t(`design:color.${name}`)}</strong>
            <code>{values.get(token)}</code>
          </li>
        ))}
      </ul>
      <Disclosure label={t("design:color.allRoles")}>
        <ul className={styles.pairs}>
          {SURFACES.map(([background, text, purpose]) => (
            <li key={background} className={styles.pair}>
              <div
                className={styles.surface}
                style={{ backgroundColor: tokenVar(background), color: tokenVar(text) }}
              >
                {t(`design:color.${purpose}`)}
              </div>
              <div className={styles.tokens}>
                <code>{background}</code>
                <code>{text}</code>
                <span>{values.get(background)}</span>
              </div>
            </li>
          ))}
        </ul>
      </Disclosure>
      <ul className={styles.swatches} aria-label={t("design:color.edges")}>
        {EDGES.map((token) => (
          <li key={token} className={styles.swatch}>
            <span
              className={styles.rule}
              aria-hidden="true"
              style={{ backgroundColor: tokenVar(token) }}
            />
            <code>{token}</code>
            <span>{values.get(token)}</span>
          </li>
        ))}
      </ul>
    </Study>
  )
}
