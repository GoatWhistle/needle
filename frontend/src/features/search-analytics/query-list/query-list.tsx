import { Link } from "react-router"
import { Icon, ScrollArea } from "@/shared/ui"
import styles from "./query-list.module.css"

export interface QueryRow {
  readonly id: string
  readonly query: string
  readonly detail: string
  readonly note?: string
}

interface QueryListProps {
  readonly label: string
  readonly rows: readonly QueryRow[]
  readonly queryLabel: string
  readonly detailLabel: string
}

export function QueryList({ label, rows, queryLabel, detailLabel }: QueryListProps) {
  return (
    <ScrollArea label={label} className={styles.viewport}>
      <table className={styles.table}>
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
                  <bdi>{row.query}</bdi>
                </Link>
              </th>
              <td>
                <span>{row.detail}</span>
                {row.note ? <small>{row.note}</small> : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </ScrollArea>
  )
}
