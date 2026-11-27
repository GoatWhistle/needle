import type { MeasuredShare } from "@/entities/search-analytics"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Meter } from "@/shared/ui/data-display/meter/meter"
import styles from "./measured-ratio.module.css"

interface MeasuredRatioProps {
  readonly tone?: "better" | "worse" | "neutral" | undefined
  readonly digits?: number
  readonly share: MeasuredShare | undefined
}

export function MeasuredRatio({ share, tone, digits = 1 }: MeasuredRatioProps) {
  const { t } = useTranslation()
  const { integer, percent } = useFormatters()

  if (!share || share.denominator === 0) {
    return <span className={styles.detail}>{t("staff:notMeasured")}</span>
  }

  return (
    <span className={styles.ratio}>
      <strong>{percent(share.numerator / share.denominator, digits)}</strong>
      <Meter
        data-direction={tone}
        aria-hidden="true"
        min={0}
        max={share.denominator}
        value={share.numerator}
      />
      <span className={styles.detail}>
        {t("staff:ratio", {
          numerator: integer(share.numerator),
          denominator: integer(share.denominator),
        })}
      </span>
    </span>
  )
}
