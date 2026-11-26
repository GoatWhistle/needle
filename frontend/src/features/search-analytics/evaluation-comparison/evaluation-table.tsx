import type { EngineMeasurement } from "@/entities/search-analytics"
import { type MessageKey, useFormatters, useTranslation } from "@/shared/i18n"
import { ScrollArea } from "@/shared/ui"
import { MeasuredRatio } from "../measured-ratio/measured-ratio"
import styles from "./evaluation-comparison.module.css"

const engines = ["smart", "baseline", "store"] as const
const measurements = [
  { key: "reference_first", label: "staff:evaluation.referenceFirst" },
  { key: "four_available", label: "staff:evaluation.fourAvailable" },
  { key: "precision_at_4", label: "staff:evaluation.precision" },
  { key: "empty", label: "staff:activity.empty" },
] as const satisfies ReadonlyArray<{ key: keyof EngineMeasurement; label: MessageKey }>

interface EvaluationTableProps {
  readonly results: readonly EngineMeasurement[]
}

export function EvaluationTable({ results }: EvaluationTableProps) {
  const { t } = useTranslation()
  const { integer } = useFormatters()
  const byEngine = new Map(results.map((result) => [result.engine, result]))

  return (
    <ScrollArea axis="inline" label={t("staff:evaluation.tableLabel")} className={styles.viewport}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">{t("staff:evaluation.measure")}</th>
            {engines.map((engine) => {
              const observed = byEngine.get(engine)?.observed
              return (
                <th key={engine} scope="col" data-primary={engine === "smart"}>
                  <strong>{t(`staff:engines.${engine}`)}</strong>
                  {observed === undefined ? null : (
                    <small>{t("staff:evaluation.observed", { value: integer(observed) })}</small>
                  )}
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody>
          {measurements.map(({ key, label }) => (
            <tr key={key}>
              <th scope="row">{t(label)}</th>
              {engines.map((engine) => (
                <td key={engine} data-primary={engine === "smart"}>
                  <MeasuredRatio share={byEngine.get(engine)?.[key]} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollArea>
  )
}
