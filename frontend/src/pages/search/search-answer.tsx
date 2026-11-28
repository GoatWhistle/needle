import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useState } from "react"
import { useLocation } from "react-router"
import { modelStatus, search } from "@/entities/catalog"
import { Results } from "@/features/catalog-search/results"
import { ComparisonSplit } from "@/features/search-comparison/comparison-split"
import { useDemoLayer } from "@/shared/demo-layer"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { useLoadingIndicator } from "@/shared/motion"
import { ErrorState, ProgressBar, Skeleton } from "@/shared/ui"
import styles from "./search-page.module.css"
import { SearchTools } from "./search-tools"

export function useAnswer(term: string, customerId: number | null, literal: boolean) {
  const location = useLocation()
  const client = useQueryClient()
  return useQuery({
    queryKey: ["buyer-search", location.key, term, customerId, literal],
    queryFn: async () => {
      const response = await search(term, customerId, literal)
      void client.invalidateQueries({ queryKey: ["search-metrics"] })
      return response
    },
    enabled: Boolean(term),
    retry: false,
    staleTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
}

interface SearchAnswerProps {
  readonly term: string
  readonly customerId: number | null
  readonly result: ReturnType<typeof useAnswer>
  readonly literal: boolean
  readonly comparedInitially: string | null
}

export function SearchAnswer({
  term,
  customerId,
  result,
  literal,
  comparedInitially,
}: SearchAnswerProps) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const demo = useDemoLayer()
  const [compared, setCompared] = useState(comparedInitially)
  const loading = useLoadingIndicator({ pending: result.isFetching, hasData: !!result.data })
  const status = useQuery({
    queryKey: ["model-status"],
    queryFn: ({ signal }) => modelStatus(signal),
    enabled: Boolean(term) && !literal && loading === "skeleton",
  })
  const usingModel =
    !literal && (status.data?.mode === "live" || status.data?.mode === "cache_only")
  const comparing = compared === term
  return (
    <>
      {term && loading === "skeleton" && !result.data && !result.isError && (
        <div className={styles.pending}>
          <ProgressBar
            label={t(usingModel ? "search:modelSelecting" : "search:searching", { query: term })}
          />
          <div className={styles.placeholder} aria-hidden="true">
            {[0, 1, 2, 3].map((row) => (
              <div key={row}>
                <Skeleton shape="block" />
                <Skeleton lines={2} />
              </div>
            ))}
          </div>
        </div>
      )}
      {result.isError && (
        <ErrorState
          title={t("search:searchError")}
          description={errors(result.error)}
          onRetry={() => void result.refetch()}
        />
      )}
      {result.data && (
        <Results
          key={result.data.search_id}
          result={result.data}
          reveal={loading === "skeleton"}
          tools={
            demo && (
              <SearchTools
                trace={result.data.trace}
                comparing={comparing}
                onCompare={(next) => setCompared(next ? term : null)}
              />
            )
          }
          replacement={
            demo && comparing ? <ComparisonSplit query={term} customerId={customerId} /> : undefined
          }
        />
      )}
      <span role="status" className="visually-hidden">
        {result.data &&
          t("search:completed", { query: result.data.query, count: result.data.available_count })}
      </span>
    </>
  )
}
