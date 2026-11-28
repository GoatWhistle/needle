import { Link } from "react-router"
import { Card, Icon } from "@/shared/ui"
import styles from "./query-examples.module.css"

interface QueryExampleProps {
  readonly label: string
  readonly query: string
  readonly customerId: number | null
}

export function QueryExample({ label, query, customerId }: QueryExampleProps) {
  const params = new URLSearchParams({ q: query })
  if (customerId !== null) params.set("profile", String(customerId))
  return (
    <Card as="article" className={styles.example}>
      <Link className={styles.query} to={`/search?${params}`} viewTransition>
        <span className={styles.label}>{label}</span>
        <strong lang="ru">{query}</strong>
        <Icon name="arrow-right" size="sm" />
      </Link>
    </Card>
  )
}
