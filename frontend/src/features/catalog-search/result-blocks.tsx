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
  vendor_verified: "search:vendorVerified",
} as const

const complementReasons = {
  "1145_650": "search:complementReasons.1145_650",
  "2050_1033": "search:complementReasons.2050_1033",
  "5184_1033": "search:complementReasons.5184_1033",
  "222320_1033": "search:complementReasons.222320_1033",
  "7388_650": "search:complementReasons.7388_650",
  "650_1033": "search:complementReasons.650_1033",
  "1033_650": "search:complementReasons.1033_650",
  "327030_650": "search:complementReasons.327030_650",
  "687_1033": "search:complementReasons.687_1033",
  "3656_650": "search:complementReasons.3656_650",
} as const

export function ResultBlocks({
  result,
  onClick,
}: {
  readonly result: SearchResult
  readonly onClick: (id: number) => void
}) {
  const { t } = useTranslation()
  const exact = result.groups
    .flatMap((group) => group.products)
    .filter((p) => p.role === "exact").length
  const firstComplement = result.blocks.findIndex((block) => block.kind === "complements")
  return result.blocks.map((block, index) => {
    const key = block.kind + block.reason + block.products[0]?.family_id
    const reasonKey =
      block.reason_code && complementReasons[block.reason_code as keyof typeof complementReasons]
    const catalogReason = block.kind === "complements" ? block.reason : ""
    const title = t(titles[block.kind as keyof typeof titles] ?? "search:complements")
    if (block.kind === "unverified")
      return (
        <div className={styles.unverified} key={key}>
          <Disclosure
            lazy
            appearance="row"
            openInitially={exact < 4}
            label={t("search:unverifiedCount", { count: block.products.length })}
          >
            <OfferList
              products={block.products}
              onClick={onClick}
              requested={result.intent.constraints}
            />
          </Disclosure>
        </div>
      )
    return (
      <section className={styles.section} key={key}>
        {(block.kind !== "complements" || index === firstComplement) && (
          <SectionHeader id={`block-${block.kind}-${block.products[0]?.family_id}`} title={title} />
        )}
        {reasonKey ? <p>{t(reasonKey)}</p> : catalogReason && <p lang="ru">{catalogReason}</p>}
        {block.kind === "vendor_verified" && <p>{t("search:vendorVerifiedNote")}</p>}
        {block.kind === "complements" || block.kind === "vendor_verified" ? (
          <ComplementStrip
            label={title}
            products={block.products}
            onClick={onClick}
            evidence={block.evidence}
          />
        ) : (
          <OfferList products={block.products} onClick={onClick} />
        )}
      </section>
    )
  })
}
