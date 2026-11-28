import { Link } from "react-router"
import type { components } from "@/shared/api"
import { Icon } from "@/shared/ui"
import { IntentReading, IntentVariants } from "./intent-variants"
import styles from "./query-list.module.css"

export interface QueryRow {
  readonly id: string
  readonly query: string
  readonly detail: string
  readonly variants?: readonly components["schemas"]["QueryVariantSchema"][]
}

interface QueryListProps {
  readonly label: string
  readonly rows: readonly QueryRow[]
  readonly queryLabel: string
  readonly detailLabel: string
}

export function QueryList({ label, rows, queryLabel, detailLabel }: QueryListProps) {
  return (
    <table className={styles.table} aria-label={label}>
      <thead>
        <tr>
          <th scope="col">{queryLabel}</th>
          <th scope="col">{detailLabel}</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id}>
            <th scope="row">
              <Link
                viewTransition
                to={{
                  pathname: "/search",
                  search: new URLSearchParams({ q: row.query }).toString(),
                }}
                className={styles.link}
              >
                <Icon name="search" size="sm" />
                <IntentReading query={row.query} decoded={row.variants?.[0]?.decoded} />
              </Link>
              {row.variants && <IntentVariants variants={row.variants} />}
            </th>
            <td>
              <span>{row.detail}</span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
