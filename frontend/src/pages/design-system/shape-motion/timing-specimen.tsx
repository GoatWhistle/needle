import { useTranslation } from "@/shared/i18n"
import { SectionHeader } from "@/shared/ui"
import { useTokenValues } from "../token-values"
import styles from "./timing-specimen.module.css"

const ACTIONS = [
  ["press", "--dur-press"],
  ["disclosure", "--dur-fast"],
  ["dialog", "--dur-base"],
  ["exit", "--dur-exit"],
  ["route", "--dur-base"],
  ["chapter", "--dur-fast"],
  ["photo", "--dur-panel"],
  ["locale", "--dur-locale-change"],
  ["theme", "--dur-theme-change"],
] as const
const TOKENS = ACTIONS.map(([, token]) => token)

export function TimingSpecimen() {
  const { t } = useTranslation()
  const values = useTokenValues(TOKENS)
  return (
    <div>
      <SectionHeader as="h3" id="timing" title={t("design:timing.title")} />
      <dl className={styles.spec}>
        {ACTIONS.map(([action, token]) => {
          const value = values.get(token)
          return (
            <div key={action} className={styles.row}>
              <dt>{t(`design:timing.${action}`)}</dt>
              <dd>
                <svg
                  className={styles.track}
                  viewBox="0 0 320 4"
                  preserveAspectRatio="none"
                  aria-hidden="true"
                >
                  <rect width={Number.parseFloat(value ?? "0")} height={4} />
                </svg>
                <code>{value}</code>
              </dd>
            </div>
          )
        })}
      </dl>
    </div>
  )
}
