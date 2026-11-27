import { useQuery } from "@tanstack/react-query"
import { useState } from "react"
import { compareSearch, type Product, type SearchResult } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, ErrorState, Icon, SectionHeader, Segmented, Skeleton } from "@/shared/ui"
import { LayoutCorrection } from "./layout-correction"
import styles from "./search-comparison.module.css"

const examples = ["layout", "server", "edition"] as const
type Example = (typeof examples)[number] | "custom"

function QueryImage({
  keyboard,
  first,
  loading,
}: {
  readonly keyboard: boolean
  readonly first: Product | undefined
  readonly loading: boolean
}) {
  if (keyboard)
    return (
      <img
        className={styles.keyboard}
        src="/design/search-keyboard.webp"
        alt=""
        width={960}
        height={640}
        fetchPriority="high"
      />
    )
  if (first) return <CatalogCover vendor={first.vendor} url={first.picture_url} eager />
  return loading ? <Skeleton lines={2} /> : <Icon name="search" size="xl" />
}

function SearchInterpretation({
  result,
  fresh,
}: {
  readonly result: SearchResult
  readonly fresh: boolean
}) {
  const { t } = useTranslation()
  const first = result.groups.flatMap((group) => group.products)[0]
  if (!first && !result.corrected_query) return null
  const corrected = result.corrected_query
  if (
    corrected?.kind === "layout" &&
    result.query.length === corrected.text.length &&
    result.query.length <= 12 &&
    /^\p{L}+$/u.test(corrected.text)
  ) {
    return (
      <LayoutCorrection
        key={result.query}
        original={result.query}
        corrected={corrected.text}
        fresh={fresh}
      />
    )
  }
  const label = result.corrected_query ? "search:lab.recognized" : "search:lab.interpreted"
  const subject = result.corrected_query?.text ?? first?.category
  return (
    <div className={styles.interpretation}>
      <span>{t(label)}</span>
      <strong lang="ru">{subject}</strong>
    </div>
  )
}

function FirstMatch({
  label,
  result,
  showLicence,
}: {
  readonly label: string
  readonly result: SearchResult
  readonly showLicence: boolean
}) {
  const { t } = useTranslation()
  const product = result.groups.flatMap((group) => group.products)[0]
  const scopes = result.ambiguous
    ? result.groups.flatMap(({ label }) =>
        label === "hardware" || label === "software" ? [t(`search:${label}`)] : [],
      )
    : []
  return (
    <div className={styles.match}>
      <dt>{label}</dt>
      <dd>
        {product ? (
          <div className={styles.product}>
            <span className={styles.thumb}>
              <CatalogCover vendor={product.vendor} url={product.picture_url} />
            </span>
            <div lang="ru">
              <small>{product.vendor}</small>
              <strong>{product.name}</strong>
            </div>
          </div>
        ) : (
          <span className={styles.empty}>{t("search:empty")}</span>
        )}
        {scopes.length > 0 && (
          <ul className={styles.groups}>
            {scopes.map((scope) => (
              <li key={scope}>{scope}</li>
            ))}
          </ul>
        )}
        {showLicence && product?.position_name && product.position_name !== product.name && (
          <p className={styles.position} lang="ru">
            {product.position_name}
          </p>
        )}
      </dd>
    </div>
  )
}

export function SearchComparison({
  customerId,
  comparison,
  onSearch,
  onExample,
}: {
  readonly customerId: number | null
  readonly comparison: string
  readonly onSearch: (query: string) => void
  readonly onExample: (query: string) => void
}) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const sampleQuery = (key: Example) =>
    key === "custom" ? comparison : t(`search:lab.queries.${key}`, { lng: "ru" })
  const matchingExample = examples.find((key) => sampleQuery(key) === comparison)
  const [selected, setSelected] = useState<Example>(
    matchingExample ?? (comparison ? "custom" : "layout"),
  )
  const choices: readonly Example[] =
    comparison && !matchingExample ? [...examples, "custom"] : examples
  const query = sampleQuery(selected)
  const report = useQuery({
    queryKey: ["search-comparison", query, customerId],
    queryFn: ({ signal }) => compareSearch(query, customerId, signal),
    staleTime: 60_000,
    retry: false,
  })
  const first = report.data?.smart.groups.flatMap((group) => group.products)[0]
  return (
    <section className={styles.section} aria-labelledby="compare-title">
      <div className={styles.heading}>
        <SectionHeader id="compare-title" title={t("search:lab.title")} />
        <Segmented
          label={t("search:lab.example")}
          value={selected}
          onChange={(key) => {
            setSelected(key)
            onExample(sampleQuery(key))
          }}
          options={choices.map((key) => ({ value: key, label: t(`search:lab.labels.${key}`) }))}
        />
      </div>
      <div className={styles.sheet}>
        <figure className={styles.plate}>
          <figcaption className={styles.caption}>
            <span>{t("search:lab.input")}</span>
            <strong lang="ru">{query}</strong>
            {report.data && (
              <SearchInterpretation result={report.data.smart} fresh={report.isFetchedAfterMount} />
            )}
          </figcaption>
          <div className={styles.visual}>
            <QueryImage keyboard={selected === "layout"} first={first} loading={report.isPending} />
          </div>
        </figure>
        <div className={styles.readout} aria-busy={report.isFetching}>
          {report.isPending && <Skeleton lines={4} />}
          {report.isError && (
            <ErrorState
              title={t("search:searchError")}
              description={errorText(report.error)}
              onRetry={() => void report.refetch()}
            />
          )}
          {report.data && (
            <dl className={styles.pair}>
              <FirstMatch
                label={t("search:lab.baseline")}
                result={report.data.baseline}
                showLicence={selected === "edition"}
              />
              <FirstMatch
                label={t("search:lab.smart")}
                result={report.data.smart}
                showLicence={selected === "edition"}
              />
            </dl>
          )}
          <Button
            variant="ghost"
            size="compact"
            className={styles.open}
            onClick={() => onSearch(query)}
          >
            {t("search:lab.open")}
            <Icon name="arrow-right" size="sm" />
          </Button>
        </div>
      </div>
    </section>
  )
}
