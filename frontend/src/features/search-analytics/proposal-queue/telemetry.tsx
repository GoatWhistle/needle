import { useTranslation } from "@/shared/i18n"
import { Disclosure } from "@/shared/ui"
import styles from "./proposal-queue.module.css"

function figure(value: unknown) {
  return typeof value === "number" ? value : null
}

export function Telemetry({ step }: { readonly step: Record<string, unknown> }) {
  const { t } = useTranslation()
  const model = typeof step.model === "string" ? step.model : null
  const calls = figure(step.model_calls)
  const input = figure(step.input_tokens)
  const output = figure(step.output_tokens)
  const cost = figure(step.cost_rub)
  const time = figure(step.task_ms)
  const price = (digits: number) =>
    cost === null
      ? null
      : t("staff:proof.cost", {
          value: cost,
          formatParams: { value: { maximumFractionDigits: digits } },
        })
  const seconds =
    time === null
      ? null
      : t("staff:diagnosis.seconds", {
          seconds: time / 1000,
          formatParams: { seconds: { maximumFractionDigits: 1 } },
        })
  const ledger = [
    calls === null ? null : t("staff:diagnosis.calls", { count: calls }),
    input === null ? null : t("staff:diagnosis.input", { count: input }),
    output === null ? null : t("staff:diagnosis.output", { count: output }),
    price(4),
  ].filter((line) => line !== null)
  if (!model && !seconds && !ledger.length) return null
  return (
    <>
      <p className={styles.usage}>
        {model && <bdi>{model}</bdi>}
        {cost !== null && <span>{price(2)}</span>}
        {seconds && <span>{seconds}</span>}
      </p>
      {ledger.length > 0 && (
        <Disclosure lazy label={t("staff:diagnosis.ledger")}>
          <ul className={styles.ledger}>
            {ledger.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </Disclosure>
      )}
    </>
  )
}
