import { useTranslation } from "@/shared/i18n"
import { SectionHeader } from "@/shared/ui"
import styles from "./query-ledger.module.css"
import { QueryRow } from "./query-row"

const examples = ["layout", "name", "task", "capacity"] as const
const columns = ["typed", "read", "found"] as const

export function QueryLedger({ customerId }: { readonly customerId: number | null }) {
  const { t } = useTranslation()
  return (
    <section className={styles.ledger} aria-labelledby="query-examples">
      <SectionHeader id="query-examples" title={t("search:start.tryNeedle")} />
      <div className={styles.head} aria-hidden="true">
        {columns.map((column) => (
          <span key={column}>{t(`search:ledger.${column}`)}</span>
        ))}
      </div>
      <ul className={styles.rows}>
        {examples.map((key) => (
          <li key={key}>
            <QueryRow
              label={t(`search:lab.labels.${key}`)}
              query={t(`search:lab.queries.${key}`, { lng: "ru" })}
              customerId={customerId}
            />
          </li>
        ))}
      </ul>
    </section>
  )
}
