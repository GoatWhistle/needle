import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useState } from "react"
import { useLocation, useSearchParams } from "react-router"
import { search } from "@/entities/catalog"
import { CatalogLanding } from "@/features/catalog-browse/catalog-landing"
import { BuyerProfile } from "@/features/catalog-search/buyer-profile"
import { Results } from "@/features/catalog-search/results"
import { SearchForm } from "@/features/catalog-search/search-form"
import { useDocumentTitle, useErrorText, useTranslation } from "@/shared/i18n"
import { useModelPreference } from "@/shared/model-preference"
import { useLoadingIndicator } from "@/shared/motion"
import { Button, ButtonLink, ErrorState, Skeleton } from "@/shared/ui"
import styles from "./search-page.module.css"

export function SearchPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("search:title"))
  const [params, setParams] = useSearchParams()
  const location = useLocation()
  const term = (params.get("q") ?? "").trim()
  const literal = params.get("literal") === "1"
  const profileId = Number(params.get("profile"))
  const customerId = Number.isSafeInteger(profileId) && profileId > 0 ? profileId : null
  const [value, setValue] = useState(term)
  useEffect(() => setValue(term), [term])
  const client = useQueryClient()
  const errors = useErrorText()
  const useModel = useModelPreference()
  const result = useQuery({
    queryKey: ["buyer-search", location.key, term, customerId, useModel, literal],
    queryFn: async () => {
      const response = await search(term, customerId, useModel, literal)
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
    next.delete("literal")
    next.set("q", query)
    setParams(next)
  }
  function changeProfile(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }
  const form = (
    <SearchForm value={value} onChange={setValue} onSearch={submit} pending={result.isFetching} />
  )
  const profile = <BuyerProfile value={customerId} onChange={changeProfile} />
  const landing = (
    <div className={styles.panel} data-landing>
      <h1 className={styles.title} tabIndex={-1}>
        {t("search:landingTitle")}
      </h1>
      <p className={styles.scope}>{t("search:catalogScope")}</p>
      {form}
      <div className={styles.tools}>
        <div className={styles.profile}>{profile}</div>
        <div className={styles.examples}>
          <span>{t("search:try")}</span>
          <Button variant="ghost" size="compact" onClick={() => submit(t("search:exampleQuery"))}>
            {t("search:exampleLabel")}
          </Button>
        </div>
      </div>
    </div>
  )
  return (
    <div className={styles.page}>
      {!term ? (
        <CatalogLanding searchPanel={landing} customerId={customerId} />
      ) : (
        <section className={styles.searchBar}>
          <h1 className="visually-hidden" tabIndex={-1}>
            {t("search:title")}
          </h1>
          {form}
          <div className={styles.resultProfile}>{profile}</div>
          <ButtonLink
            to={customerId === null ? "/search" : `/search?profile=${customerId}`}
            variant="secondary"
            icon="home"
            className={styles.back}
          >
            {t("search:backToCatalog")}
          </ButtonLink>
        </section>
      )}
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
