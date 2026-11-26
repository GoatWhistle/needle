import type { familyPositions } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure, Icon } from "@/shared/ui"
import styles from "./family-variants.module.css"

type Position = Awaited<ReturnType<typeof familyPositions>>["positions"][number]

interface Props {
  readonly position: Position
  readonly varying: ReadonlySet<string>
  readonly prefix: string
  readonly onClick: () => void
}

export function VariantRow({ position, prefix, varying, onClick }: Props) {
  const { t } = useTranslation()
  const format = useFormatters()
  const suffix = (
    prefix && position.name.startsWith(prefix) ? position.name.slice(prefix.length) : position.name
  )
    .trim()
    .replace(/^[,;:\s]+/, "")
  const attrs = Object.entries(position.attributes)
  const differences = prefix
    ? []
    : attrs.filter(([key, value]) => varying.has(key) && value).slice(0, 3)
  const name = differences[0]?.[1] || suffix || t("search:variantNumber", { id: position.id })
  const href = position.url && /^https?:\/\//i.test(position.url) ? position.url : undefined
  const summary = (
    <span className={styles.summary} title={position.name}>
      <span className={styles.identity} lang={suffix ? "ru" : undefined}>
        <strong>{name}</strong>
        {differences.length > 1 && (
          <span className={styles.facts}>
            {differences.slice(1).map(([key, value]) => (
              <span key={key}>{value}</span>
            ))}
          </span>
        )}
      </span>{" "}
      <span className={styles.price}>
        {position.price === null ? t("search:quote") : format.money(position.price, "RUB")}
      </span>
    </span>
  )
  return (
    <li className={styles.item}>
      {attrs.length || href ? (
        <Disclosure label={summary} appearance="row" lazy>
          <div className={styles.detail}>
            {differences.length > 0 && (
              <p lang="ru" className={styles.fullName}>
                {position.name}
              </p>
            )}
            {attrs.length > 0 && (
              <dl lang="ru">
                {attrs.map(([key, value]) => (
                  <div key={key}>
                    <dt>{key}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            )}
            {href && (
              <a href={href} target="_blank" rel="noreferrer" onClick={onClick}>
                {t("search:store")} <Icon name="external-link" size="sm" />
              </a>
            )}
          </div>
        </Disclosure>
      ) : (
        summary
      )}
    </li>
  )
}
