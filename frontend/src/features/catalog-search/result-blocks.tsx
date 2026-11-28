import type { SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import { Disclosure, SectionHeader } from "@/shared/ui"
import { ComplementStrip } from "./complement-strip"
import { OfferList } from "./offer-list"
import styles from "./results.module.css"

const titles = {
  promotion: "search:promotion",
  requested: "search:sought",
  complements: "search:complements",
  unverified: "search:unverifiedOffers",
} as const

export function ResultBlocks({
  blocks,
  onClick,
}: {
  readonly blocks: SearchResult["blocks"]
  readonly onClick: (id: number) => void
}) {
  const { t } = useTranslation()
  return blocks.map((block) => {
    const key = block.kind + block.reason + block.products[0]?.family_id
    const title = t(titles[block.kind as keyof typeof titles] ?? "search:complements")
    if (block.kind === "unverified")
      return (
        <div className={styles.unverified} key={key}>
          <Disclosure
            lazy
            appearance="row"
            label={t("search:unverifiedCount", { count: block.products.length })}
          >
            {block.reason && <p lang="ru">{block.reason}</p>}
            <OfferList products={block.products} onClick={onClick} compact />
          </Disclosure>
        </div>
      )
    return (
      <section className={styles.section} key={key}>
        <SectionHeader id={`block-${block.kind}-${block.products[0]?.family_id}`} title={title} />
        {block.reason && <p lang="ru">{block.reason}</p>}
        {block.kind === "complements" ? (
          <ComplementStrip label={title} products={block.products} onClick={onClick} />
        ) : (
          <OfferList products={block.products} onClick={onClick} compact />
        )}
      </section>
    )
  })
}
