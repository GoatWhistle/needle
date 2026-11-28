import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query"
import { clsx } from "clsx"
import { useState } from "react"
import { familyPositions } from "@/entities/catalog"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { Button, ErrorState, Select, Sheet, Spinner } from "@/shared/ui"
import styles from "./family-variants.module.css"
import { VariantRow } from "./variant-row"

interface Props {
  readonly familyId: number
  readonly familyName: string
  readonly count: number
  readonly from?: number | null
  readonly onClick: (id: number) => void
}

export function FamilyVariants({ familyId, familyName, count, from, onClick }: Props) {
  const { t } = useTranslation()
  const { money } = useFormatters()
  const [open, setOpen] = useState(false)
  return (
    <>
      <Button
        variant="ghost"
        icon="layers"
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(true)}
      >
        {from
          ? t("search:variantsFrom", {
              variants: t("search:variants", { count }),
              price: money(from / 100, "RUB"),
            })
          : t("search:variantsAction")}
      </Button>
      <Sheet
        open={open}
        onOpenChange={setOpen}
        title={<span lang="ru">{familyName}</span>}
        closeLabel={t("search:closeVariants")}
        className={clsx(styles.sheet)}
      >
        <VariantInventory familyId={familyId} familyName={familyName} onClick={onClick} />
      </Sheet>
    </>
  )
}

type InventoryProps = Omit<Props, "count">

function VariantInventory({ familyId, familyName, onClick }: InventoryProps) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const [filter, setFilter] = useState({ attribute: "", value: "" })
  const attribute = filter.value ? filter.attribute : ""
  const page = useInfiniteQuery({
    queryKey: ["family-positions", familyId, attribute, filter.value],
    initialPageParam: 0,
    placeholderData: keepPreviousData,
    queryFn: ({ pageParam, signal }) =>
      familyPositions(familyId, attribute, filter.value, 20, pageParam, signal),
    getNextPageParam: (last, _pages, start) => {
      const end = start + last.positions.length
      return end < last.total && last.positions.length > 0 ? end : undefined
    },
  })
  const first = page.data?.pages[0]
  if (!first && page.isError) {
    return (
      <ErrorState
        title={t("search:variantError")}
        description={errors(page.error)}
        onRetry={() => void page.refetch()}
      />
    )
  }
  if (!first) return <Spinner label={t("search:variantsLoading")} />
  const positions = page.data?.pages.flatMap((p) => p.positions) ?? []
  const facets = first.facets.filter((f) => f.values.length > 1)
  const varying = new Set(facets.map((f) => f.name))
  const facet = facets.find((f) => f.name === filter.attribute)
  return (
    <div className={styles.panel}>
      {first.common_prefix && first.common_prefix !== familyName && (
        <p className={styles.prefix} lang="ru">
          {first.common_prefix}
        </p>
      )}
      {facets.length > 0 && (
        <div className={styles.filters}>
          <Select
            label={t("search:variantAttribute")}
            value={filter.attribute}
            options={[
              { value: "", label: t("search:anyAttribute") },
              ...facets.map((f) => ({ value: f.name, label: f.name })),
            ]}
            onChange={(name) => setFilter({ attribute: name, value: "" })}
          />
          <Select
            label={t("search:variantValue")}
            value={filter.value}
            disabled={!facet}
            options={[
              { value: "", label: t("search:anyValue") },
              ...(facet?.values ?? []).map((v) => ({
                value: v,
                label: t("search:facetCount", { value: v, count: facet?.counts[v] ?? 0 }),
              })),
            ]}
            onChange={(value) => setFilter({ ...filter, value })}
          />
        </div>
      )}
      <div className={styles.meta}>
        <span role="status">
          {first.total
            ? t("search:variantRange", { first: 1, last: positions.length, total: first.total })
            : t("search:variantEmpty")}
        </span>
        {positions.length > 1 && <span>{t("search:lowestPriceFirst")}</span>}
      </div>
      <ul className={styles.list} aria-busy={page.isPlaceholderData}>
        {positions.map((p) => (
          <VariantRow
            key={p.id}
            position={p}
            prefix={first.common_prefix}
            varying={varying}
            onClick={() => onClick(familyId)}
          />
        ))}
      </ul>
      {page.isFetchNextPageError ? (
        <ErrorState
          title={t("search:variantError")}
          description={errors(page.error)}
          onRetry={() => void page.fetchNextPage()}
        />
      ) : (
        page.hasNextPage && (
          <Button
            variant="secondary"
            icon="layers"
            pending={page.isFetchingNextPage}
            disabled={page.isPlaceholderData}
            onClick={() => void page.fetchNextPage()}
          >
            {t("search:moreVariants")}
          </Button>
        )
      )}
    </div>
  )
}
