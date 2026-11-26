import { useFormatters, useTranslation } from "@/shared/i18n"
import { Icon, type IconName, type IconSize } from "@/shared/ui"
import { Study } from "./study"
import { tokenVar, useTokenValues } from "./token-values"
import styles from "./type-icons.module.css"

const TYPE = [
  "display",
  "heading-lg",
  "heading",
  "subheading",
  "body",
  "body-sm",
  "label",
  "caption",
] as const
const WEIGHTS = [
  "--weight-regular",
  "--weight-medium",
  "--weight-semibold",
  "--weight-bold",
] as const
const ICON_SIZES = ["sm", "md", "lg", "xl"] as const satisfies readonly IconSize[]
const GLYPHS = [
  "search",
  "check",
  "close",
  "info",
  "alert",
  "success",
  "empty",
  "home",
  "loader",
  "refresh",
  "retry",
  "theme-light",
  "theme-dark",
  "download",
  "external-link",
  "arrow-down-right",
  "frame",
  "zoom-in",
] as const satisfies readonly IconName[]
const ICON_TOKENS = [
  ...ICON_SIZES.map((size) => `--icon-${size}` as const),
  "--icon-stroke",
] as const
const TYPE_TOKENS = [
  ...TYPE.flatMap((size) => [`--font-size-${size}` as const, `--line-height-${size}` as const]),
  ...WEIGHTS,
]
const PRICES = [5490, 8990, 12390] as const
const NUMERIC_TOKEN = "--font-numeric"

export function TypeExamples() {
  const { t } = useTranslation()
  const format = useFormatters()
  const values = useTokenValues(TYPE_TOKENS)
  return (
    <Study id="type" title={t("design:chapters.type")} description={t("design:type.hint")}>
      <ul className={styles.typeList}>
        {TYPE.map((size) => {
          const token = `--font-size-${size}` as const
          const height = `--line-height-${size}` as const
          return (
            <li key={size} className={styles.typeRow}>
              <div className={styles.caption}>
                <code>{token}</code>
                <span>{values.get(token)}</span>
                <span>{t("design:type.lineHeight", { value: values.get(height) })}</span>
              </div>
              <p
                className={styles.specimen}
                style={{ fontSize: tokenVar(token), lineHeight: tokenVar(height) }}
              >
                {t("design:type.specimen")}
              </p>
            </li>
          )
        })}
      </ul>
      <ul className={styles.glyphList} aria-label={t("design:type.weights")}>
        {WEIGHTS.map((weight) => (
          <li key={weight} className={styles.glyph}>
            <span style={{ fontWeight: tokenVar(weight) }}>{t("design:type.specimen")}</span>
            <code>{values.get(weight)}</code>
          </li>
        ))}
      </ul>
      <div className={styles.caption}>
        <strong>{t("design:type.numbers")}</strong>
        <div className={styles.numbers}>
          {PRICES.map((price) => (
            <span key={price}>{format.money(price, "RUB")}</span>
          ))}
        </div>
        <code>{NUMERIC_TOKEN}</code>
      </div>
    </Study>
  )
}

export function IconExamples() {
  const { t } = useTranslation()
  const values = useTokenValues(ICON_TOKENS)
  return (
    <Study id="icons" title={t("design:chapters.icons")} description={t("design:icons.hint")}>
      <ul className={styles.glyphList} aria-label={t("design:icons.sizes")}>
        {ICON_SIZES.map((size) => {
          const token = `--icon-${size}`
          return (
            <li key={size} className={styles.glyph}>
              <Icon name="search" size={size} />
              <code>{token}</code>
              <span>{values.get(token)}</span>
            </li>
          )
        })}
      </ul>
      <p className={styles.caption}>
        {t("design:icons.stroke", { value: values.get("--icon-stroke") })}
      </p>
      <ul className={styles.glyphList} aria-label={t("design:icons.registry")}>
        {GLYPHS.map((name) => (
          <li key={name} className={styles.glyph}>
            <Icon name={name} />
            <code>{name}</code>
          </li>
        ))}
      </ul>
    </Study>
  )
}
