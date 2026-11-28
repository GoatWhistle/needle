import { useTranslation } from "@/shared/i18n"
import { Button, type IconName, ScrollArea, SectionHeader } from "@/shared/ui"
import styles from "./catalog-shortcuts.module.css"

export const categories = ["office", "antivirus", "os", "backup", "servers", "laptops"] as const
const categoryIcons = {
  os: "monitor",
  antivirus: "shield",
  office: "documents",
  backup: "backup",
  servers: "server",
  laptops: "laptop",
} as const satisfies Record<(typeof categories)[number], IconName>
const examples = ["layout", "server", "cad", "office"] as const

export function CatalogCategories({
  onSearch,
  inline = false,
}: {
  readonly onSearch: (query: string) => void
  readonly inline?: boolean
}) {
  const { t } = useTranslation()
  return (
    <nav
      className={styles.categories}
      data-inline={inline}
      aria-label={t("search:categoryShortcuts")}
    >
      {!inline && <SectionHeader id="catalog-categories" title={t("search:categoryShortcuts")} />}
      <ScrollArea axis="inline" label={t("search:categoryShortcuts")}>
        <div className={styles.categoryList}>
          {categories.map((category) => (
            <Button
              variant="ghost"
              icon={inline ? undefined : categoryIcons[category]}
              size="compact"
              className={styles.category}
              key={category}
              onClick={() => onSearch(t(`search:categoryQueries.${category}`, { lng: "ru" }))}
            >
              {t(`search:categoryLabels.${category}`)}
            </Button>
          ))}
        </div>
      </ScrollArea>
    </nav>
  )
}

export function CatalogShortcuts({ onSearch }: { readonly onSearch: (query: string) => void }) {
  const { t } = useTranslation()
  return (
    <div className={styles.shortcuts}>
      <CatalogCategories onSearch={onSearch} />
      <section className={styles.examples} aria-label={t("search:try")}>
        <SectionHeader id="catalog-examples" title={t("search:try")} />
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
