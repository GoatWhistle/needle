import { useTranslation } from "@/shared/i18n"
import { SectionHeader } from "@/shared/ui"
import { QueryExample } from "./query-example"
import styles from "./query-examples.module.css"

const examples = ["layout", "capacity", "server", "edition"] as const

export function QueryExamples({ customerId }: { readonly customerId: number | null }) {
  const { t } = useTranslation()
  return (
    <section className={styles.section} aria-labelledby="query-examples">
      <SectionHeader id="query-examples" title={t("search:start.tryNeedle")} />
      <ul className={styles.list}>
        {examples.map((key) => (
          <li key={key}>
            <QueryExample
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
