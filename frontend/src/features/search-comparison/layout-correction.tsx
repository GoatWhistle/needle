import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { staggerStyle, useReducedMotion } from "@/shared/motion"
import { Button } from "@/shared/ui"
import styles from "./layout-correction.module.css"

interface LayoutCorrectionProps {
  readonly original: string
  readonly corrected: string
  readonly fresh: boolean
}

export function LayoutCorrection({ original, corrected, fresh }: LayoutCorrectionProps) {
  const { t } = useTranslation()
  const reduced = useReducedMotion()
  const [play, setPlay] = useState(() =>
    fresh && document.documentElement.dataset.inputModality !== "keyboard" ? 1 : 0,
  )
  return (
    <div className={styles.correction}>
      <div>
        <span className={styles.label}>{t("search:lab.recognized")}</span>
        <strong lang="ru" className={styles.word}>
          <span className="visually-hidden">{corrected}</span>
          <span
            key={play}
            className={styles.letters}
            data-playing={play > 0 && !reduced}
            aria-hidden="true"
          >
            {Array.from(corrected, (letter, index) => (
              <span
                className={styles.cell}
                data-original={original[index]}
                style={staggerStyle(index)}
                key={corrected.slice(0, index + 1)}
              >
                <span>{letter}</span>
              </span>
            ))}
          </span>
        </strong>
      </div>
      {!reduced && (
        <Button
          variant="ghost"
          size="compact"
          icon="retry"
          className={styles.replay}
          aria-label={t("search:lab.replay")}
          title={t("search:lab.replay")}
          onClick={() => setPlay((count) => count + 1)}
        >
          <span className="visually-hidden">{t("search:lab.replay")}</span>
        </Button>
      )}
    </div>
  )
}
