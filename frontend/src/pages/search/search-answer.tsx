import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useLocation, useSearchParams } from "react-router"
import { search } from "@/entities/catalog"
import { Results } from "@/features/catalog-search/results"
import { SearchTrace } from "@/features/catalog-search/search-trace/search-trace"
import { ComparisonSplit } from "@/features/search-comparison/comparison-split"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { useLoadingIndicator } from "@/shared/motion"
import { ErrorState, ProgressBar, Skeleton } from "@/shared/ui"
import { ResultTabs, resultView } from "./result-tabs"
import { searchKeyOf } from "./search-key"
import styles from "./search-page.module.css"

export function useAnswer(term: string, customerId: number | null, literal: boolean) {
  const searchKey = searchKeyOf(useLocation())
  const client = useQueryClient()
  return useQuery({
    queryKey: ["buyer-search", searchKey, term, customerId, literal],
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
}

export function SearchAnswer({ term, customerId, result }: SearchAnswerProps) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const [params] = useSearchParams()
  const view = resultView(params)
  const loading = useLoadingIndicator({ pending: result.isFetching, hasData: !!result.data })
  return (
    <>
      {term && loading === "skeleton" && !result.data && !result.isError && (
        <div className={styles.pending}>
          <ProgressBar label={t("search:searching", { query: term })} />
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
          tools={<ResultTabs />}
          replacement={
            view === "compare" ? (
              <ComparisonSplit result={result.data} customerId={customerId} />
            ) : view === "trace" ? (
              <SearchTrace result={result.data} />
            ) : undefined
          }
        />
      )}
      <span role="status" className="visually-hidden">
        {result.data && t("search:completed", { count: result.data.available_count })}
      </span>
    </>
  )
}
