import { Link, useSearchParams } from "react-router"
import type { SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import styles from "./results.module.css"

const reasons = {
  layout: "search:correctLayout",
  transliteration: "search:correctTransliteration",
  spelling: "search:correctSpelling",
} as const

export function QueryCorrection({ result }: { result: SearchResult }) {
  const { t } = useTranslation()
  const [params] = useSearchParams()
  const correction = result.corrected_query
  if (!correction) return null
  const literal = new URLSearchParams(params)
  literal.set("q", result.query)
  literal.set("literal", "1")
  return (
    <p className={styles.correction}>
      <span>{t(reasons[correction.kind])}</span>
      <Link to={{ pathname: "/search", search: literal.toString() }}>
        {t("search:searchLiteral", { query: result.query })}
      </Link>
    </p>
  )
}
