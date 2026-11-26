import { useTranslation } from "@/shared/i18n"
import { Button } from "@/shared/ui"
import styles from "./catalog-shortcuts.module.css"

const categories = ["os", "antivirus", "office", "backup", "servers", "laptops"] as const
const examples = ["layout", "server", "cad", "office"] as const

export function CatalogShortcuts({ onSearch }: { readonly onSearch: (query: string) => void }) {
  const { t } = useTranslation()
  return (
    <div className={styles.shortcuts}>
      <nav className={styles.categories} aria-label={t("search:categoryShortcuts")}>
        {categories.map((category) => (
          <Button
            variant="secondary"
            size="compact"
            className={styles.category}
            key={category}
            onClick={() => onSearch(t(`search:categoryQueries.${category}`, { lng: "ru" }))}
          >
            {t(`search:categoryLabels.${category}`)}
          </Button>
        ))}
      </nav>
      <section className={styles.examples} aria-label={t("search:try")}>
        <span>{t("search:try")}</span>
        <Button
          variant="ghost"
          size="compact"
          className={styles.example}
          onClick={() => onSearch(t("search:exampleQuery"))}
        >
          {t("search:exampleLabel")}
        </Button>
        {examples.map((example) => (
          <Button
            key={example}
            variant="ghost"
            size="compact"
            className={styles.example}
            onClick={() => onSearch(t(`search:exampleShortcuts.${example}`, { lng: "ru" }))}
          >
            {t(`search:exampleShortcuts.${example}`)}
          </Button>
        ))}
      </section>
    </div>
  )
}
