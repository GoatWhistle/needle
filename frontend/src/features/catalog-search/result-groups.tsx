import { useState } from "react"
import type { ResultGroup, SearchResult } from "@/entities/catalog"
import { useTranslation } from "@/shared/i18n"
import { Button, SectionHeader } from "@/shared/ui"
import { GroupAvailability } from "./group-availability"
import { OfferList } from "./offer-list"
import styles from "./results.module.css"

const groupKeys = {
  hardware: "search:hardware",
  software: "search:software",
  results: "search:results",
  endpoint: "search:scopeNames.endpoint",
  office: "search:scopeNames.office",
  accounting: "search:scopeNames.accounting",
  vpn: "search:scopeNames.vpn",
  mail: "search:scopeNames.mail",
  cad: "search:scopeNames.cad",
  meetings: "search:scopeNames.meetings",
  remote: "search:scopeNames.remote",
  signature: "search:scopeNames.signature",
  backup: "search:scopeNames.backup",
  laser_printer: "search:scopeNames.laser_printer",
  operating_systems: "search:scopeNames.operating_systems",
  linux_os: "search:scopeNames.linux_os",
  databases: "search:scopeNames.databases",
  virtualization: "search:scopeNames.virtualization",
  vulnerability_scanning: "search:scopeNames.vulnerability_scanning",
} as const

export function ResultGroups({
  result,
  onClick,
}: {
  readonly result: SearchResult
  readonly onClick: (id: number) => void
}) {
  const { t } = useTranslation()
  const [selected, setSelected] = useState<number | null>(null)
  const analogOf = result.blocks.find((block) => block.kind === "requested")?.products.at(0)?.name
  function groupName(group: ResultGroup) {
    if (
      [t("search:serverTerm"), "server"].includes(result.intent.normalized.toLowerCase()) ||
      result.intent.normalized === t("search:serverTerm", { lng: "ru" })
    ) {
      if (group.label === "hardware") return t("search:servers")
      if (group.label === "software") return t("search:serverSoftware")
    }
    if (Object.hasOwn(groupKeys, group.label)) {
      return t(groupKeys[group.label as keyof typeof groupKeys])
    }
    return group.products[0]?.category ?? group.label
  }
  return (
    <>
      {result.ambiguous && (
        <section className={styles.clarify}>
          <SectionHeader id="search-clarification" as="h3" title={t("search:clarify")} />
          <div className={styles.choices}>
            <Button
              variant={selected === null ? "primary" : "secondary"}
              aria-pressed={selected === null}
              onClick={() => setSelected(null)}
            >
              {t("search:all")}
            </Button>
            {result.groups.map((g, i) => (
              <Button
                key={g.label + g.category_id}
                aria-pressed={selected === i}
                variant={selected === i ? "primary" : "secondary"}
                onClick={() => setSelected(i)}
              >
                {groupName(g)}
              </Button>
            ))}
          </div>
        </section>
      )}
      {result.groups.map((g, i) => {
        if (!g.products.length || (selected !== null && selected !== i)) return null
        const sought = g.products.find((p) => p.role === "requested")
        const headed = result.ambiguous || result.first_category !== null || g.label !== "results"
        const title =
          g.label === "results" && result.first_category !== null
            ? (g.products.find((p) => p.category_id === result.first_category)?.category ??
              groupName(g))
            : groupName(g)
        return (
          <section className={styles.section} key={g.label + g.category_id}>
            {headed && <SectionHeader id={`group-${i}`} title={title} />}
            <GroupAvailability group={g} />
            <OfferList
              products={sought ? [sought, ...g.products.filter((p) => p !== sought)] : g.products}
              matched={result.intent.attributes}
              analogOf={analogOf}
              onClick={onClick}
              showVerdict
            />
          </section>
        )
      })}
    </>
  )
}
