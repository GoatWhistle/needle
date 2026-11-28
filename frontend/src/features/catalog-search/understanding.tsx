import { Link, useSearchParams } from "react-router"
import type { SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import styles from "./understanding.module.css"

const corrections = {
  layout: "search:understood.layout",
  transliteration: "search:understood.transliteration",
  spelling: "search:understood.spelling",
} as const

export function Understanding({ result }: { readonly result: SearchResult }) {
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const correction = result.corrected_query
  const constraints = result.intent.constraints
  const literal = new URLSearchParams(params)
  literal.set("q", result.query)
  literal.set("literal", "1")
  return (
    <div className={styles.understanding}>
      <span id="understood">{t("search:understood.label")}</span>
      <ul aria-labelledby="understood">
        <li lang="ru">
          <strong>{correction?.text ?? result.intent.normalized}</strong>
        </li>
        {(constraints?.capacity ?? []).map(({ minimum, unit }) => (
          <li key={unit}>{t(`search:capacity.${unit}`, { count: minimum })}</li>
        ))}
        {(constraints?.purchase ?? [])
          .filter((purchase) => purchase.source)
          .map(({ mode }) => (
            <li key={mode}>{t(`search:purchaseModes.${mode}`)}</li>
          ))}
        {result.ambiguous && <li>{t("search:understood.ambiguous")}</li>}
        {correction && <li>{t(corrections[correction.kind])}</li>}
      </ul>
      {correction && (
        <Link className={styles.literal} to={{ pathname: "/search", search: literal.toString() }}>
          {t("search:searchLiteral", { query: result.query })}
        </Link>
      )}
    </div>
  )
}
