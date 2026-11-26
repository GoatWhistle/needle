import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { familyPositions } from "@/entities/catalog"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { Button, Disclosure, ErrorState, Icon, Select, Spinner } from "@/shared/ui"
import styles from "./family-variants.module.css"

const limit = 20

function usePositions(id: number, attribute: string, value: string, offset: number) {
  const name = value ? attribute : ""
  return useQuery({
    queryKey: ["family-positions", id, name, value, offset],
    queryFn: ({ signal }) => familyPositions(id, name, value, limit, offset, signal),
  })
}

interface Props {
  readonly familyId: number
  readonly onClick: (id: number) => void
}

export function FamilyVariants({ familyId, onClick }: Props) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const [filter, setFilter] = useState({ attribute: "", value: "", offset: 0 })
  const initial = usePositions(familyId, "", "", 0)
  const page = usePositions(familyId, filter.attribute, filter.value, filter.offset)
  const facets = initial.data?.facets ?? []
  const facet = facets.find((f) => f.name === filter.attribute)
  return (
    <div className={styles.panel}>
      {facets.length > 0 && (
        <div className={styles.filters}>
          <Select
            label={t("search:variantAttribute")}
            value={filter.attribute}
            options={[
              { value: "", label: t("search:anyAttribute") },
              ...facets.map((f) => ({ value: f.name, label: f.name })),
            ]}
            onChange={(attribute) => setFilter({ attribute, value: "", offset: 0 })}
          />
          <Select
            label={t("search:variantValue")}
            value={filter.value}
            disabled={!facet}
            options={[
              { value: "", label: t("search:anyValue") },
              ...(facet?.values ?? []).map((v) => ({ value: v, label: v })),
            ]}
            onChange={(value) => setFilter({ ...filter, value, offset: 0 })}
          />
        </div>
      )}
      {page.isError ? (
        <ErrorState
          title={t("search:variantError")}
          description={errors(page.error)}
          onRetry={() => void page.refetch()}
        />
      ) : page.data ? (
        <>
          <p role="status" className={styles.count}>
            {page.data.total
              ? t("search:variantRange", {
                  first: filter.offset + 1,
                  last: filter.offset + page.data.positions.length,
                  total: page.data.total,
                })
              : t("search:variantEmpty")}
          </p>
          <ul className={styles.list}>
            {page.data.positions.map((position) => (
              <Variant key={position.id} position={position} onClick={() => onClick(familyId)} />
            ))}
          </ul>
          {page.data.total > limit && (
            <div className={styles.pager}>
              <Button
                variant="secondary"
                disabled={!filter.offset}
                onClick={() => setFilter({ ...filter, offset: Math.max(0, filter.offset - limit) })}
              >
                {t("search:previousVariants")}
              </Button>
              <Button
                variant="secondary"
                disabled={filter.offset + limit >= page.data.total}
                onClick={() => setFilter({ ...filter, offset: filter.offset + limit })}
              >
                {t("search:nextVariants")}
              </Button>
            </div>
          )}
        </>
      ) : (
        <Spinner label={t("search:variantsLoading")} />
      )}
    </div>
  )
}

type Position = Awaited<ReturnType<typeof familyPositions>>["positions"][number]

function Variant({
  position: p,
  onClick,
}: {
  readonly position: Position
  readonly onClick: () => void
}) {
  const { t } = useTranslation()
  const format = useFormatters()
  const href = p.url && /^https?:\/\//i.test(p.url) ? p.url : undefined
  const attrs = Object.entries(p.attributes)
  return (
    <li className={styles.item}>
      <div>
        {href ? (
          <a className={styles.link} href={href} target="_blank" rel="noreferrer" onClick={onClick}>
            <span lang="ru">{p.name}</span>
            <Icon name="external-link" size="sm" />
          </a>
        ) : (
          <span lang="ru">{p.name}</span>
        )}
        {attrs.length > 0 && (
          <div className={styles.details}>
            <Disclosure label={t("search:offerSpecs")} lazy>
              <dl lang="ru">
                {attrs.map(([name, value]) => (
                  <div key={name}>
                    <dt>{name}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
            </Disclosure>
          </div>
        )}
      </div>
      <strong className={styles.price}>
        {p.price === null ? t("search:quote") : format.money(p.price, "RUB")}
      </strong>
    </li>
  )
}
