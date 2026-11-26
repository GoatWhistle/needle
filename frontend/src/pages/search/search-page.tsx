import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useState } from "react"
import { useLocation, useSearchParams } from "react-router"
import { search } from "@/entities/catalog"
import { BuyerProfile } from "@/features/catalog-search/buyer-profile"
import { Results } from "@/features/catalog-search/results"
import { SearchForm } from "@/features/catalog-search/search-form"
import { useDocumentTitle, useErrorText, useTranslation } from "@/shared/i18n"
import { useModelPreference } from "@/shared/model-preference"
import { useLoadingIndicator } from "@/shared/motion"
import { Button, ErrorState, Skeleton } from "@/shared/ui"
import styles from "./search-page.module.css"

export function SearchPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("search:title"))
  const [params, setParams] = useSearchParams()
  const location = useLocation()
  const term = (params.get("q") ?? "").trim()
  const profileId = Number(params.get("profile"))
  const customerId = Number.isSafeInteger(profileId) && profileId > 0 ? profileId : null
  const [value, setValue] = useState(term)
  useEffect(() => setValue(term), [term])
  const client = useQueryClient()
  const errors = useErrorText()
  const useModel = useModelPreference()
  const result = useQuery({
    queryKey: ["buyer-search", location.key, term, customerId, useModel],
    queryFn: async () => {
      const response = await search(term, customerId, useModel)
      void client.invalidateQueries({ queryKey: ["search-metrics"] })
      return response
    },
    enabled: Boolean(term),
    retry: false,
    staleTime: 0,
    refetchOnWindowFocus: false,
    refetchOnReconnect: false,
  })
  const loading = useLoadingIndicator({ pending: result.isFetching, hasData: !!result.data })
  function submit(query: string) {
    setValue(query)
    const next = new URLSearchParams(params)
    next.set("q", query)
    setParams(next)
  }
  function changeProfile(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }
  return (
    <div className={styles.page}>
      <section className={styles.intro} data-start={!term}>
        <div className={styles.panel}>
          <h1 className={styles.title} tabIndex={-1}>
            {t("search:title")}
          </h1>
          {!term && <p>{t("search:intro")}</p>}
          <SearchForm
            value={value}
            onChange={setValue}
            onSearch={submit}
            pending={result.isFetching}
          />
          <div className={styles.profile}>
            <BuyerProfile value={customerId} onChange={changeProfile} />
          </div>
          {!term && (
            <div className={styles.examples}>
              <span>{t("search:try")}</span>
              <Button
                variant="ghost"
                icon="arrow-down-right"
                onClick={() => submit(t("search:exampleQuery"))}
              >
                {t("search:exampleLabel")}
              </Button>
            </div>
          )}
        </div>
        {!term && (
          <img
            className={styles.material}
            alt=""
            src="/design/optical-disc.webp"
            width={1440}
            height={960}
          />
        )}
      </section>
      {loading === "skeleton" && !result.data && !result.isError && <Skeleton lines={4} />}
      {result.isError && (
        <ErrorState
          title={t("search:searchError")}
          description={errors(result.error)}
          onRetry={() => void result.refetch()}
        />
      )}
      {result.data && <Results key={result.data.search_id} result={result.data} />}
    </div>
  )
}
