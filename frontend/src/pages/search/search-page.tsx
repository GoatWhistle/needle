import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { Link, useLocation, useOutletContext, useSearchParams } from "react-router"
import { search } from "@/entities/catalog"
import { CatalogLanding } from "@/features/catalog-browse/catalog-landing"
import { CatalogShortcuts } from "@/features/catalog-browse/catalog-shortcuts"
import { buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { Results } from "@/features/catalog-search/results"
import { SearchForm } from "@/features/catalog-search/search-form"
import { VoiceButton } from "@/features/voice-input"
import { useDocumentTitle, useErrorText, useTranslation } from "@/shared/i18n"
import { useModelPreference } from "@/shared/model-preference"
import { prefersReducedMotion, useLoadingIndicator } from "@/shared/motion"
import { ErrorState, Icon, ProgressBar, Skeleton } from "@/shared/ui"
import type { SearchComboboxHandle } from "@/shared/ui/forms/search-combobox/search-combobox"
import styles from "./search-page.module.css"
import { SearchStart } from "./search-start"

export function SearchPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("search:title"))
  const [params, setParams] = useSearchParams()
  const location = useLocation()
  const searchHost = useOutletContext<HTMLDivElement | null>()
  const queryControl = useRef<SearchComboboxHandle>(null)
  const term = (params.get("q") ?? "").trim()
  const comparison = (params.get("compare") ?? "").trim().slice(0, 256)
  const literal = params.get("literal") === "1"
  const customerId = buyerProfileId(params)
  const catalogue = params.get("view") === "catalog"
  const catalogueParams = new URLSearchParams({ view: "catalog" })
  if (customerId !== null) catalogueParams.set("profile", String(customerId))
  const catalogUrl = `/search?${catalogueParams}`
  const inputTerm = term || comparison
  const [value, setValue] = useState(inputTerm)
  useEffect(() => setValue(inputTerm), [inputTerm])
  const compareParams = new URLSearchParams({ compare: term })
  if (customerId !== null) compareParams.set("profile", String(customerId))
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
    next.delete("compare")
    next.set("q", query)
    setParams(next, {
      viewTransition:
        !term &&
        document.documentElement.dataset.inputModality !== "keyboard" &&
        !prefersReducedMotion(),
    })
  }
  const form = (
    <SearchForm
      ref={queryControl}
      value={value}
      onChange={setValue}
      onSearch={submit}
      pending={result.isFetching}
      endSlot={<VoiceButton onTranscript={(query) => queryControl.current?.submitQuery(query)} />}
    />
  )
  const masthead = (
    <div className={styles.panel}>
      <h1 className={styles.title} tabIndex={-1}>
        {t("search:landingTitle")}
      </h1>
      <p className={styles.scope}>{t("search:catalogScope")}</p>
    </div>
  )
  return (
    <div className={styles.page}>
      {searchHost && createPortal(form, searchHost)}
      {!term && !catalogue && (
        <SearchStart
          key={comparison}
          comparison={comparison}
          onExample={setValue}
          catalogUrl={catalogUrl}
          customerId={customerId}
          onSearch={submit}
        />
      )}
      {!term && catalogue && (
        <CatalogLanding
          heading={masthead}
          shortcuts={<CatalogShortcuts onSearch={submit} />}
          customerId={customerId}
        />
      )}
      {term && (
        <section className={styles.searchBar}>
          <h1 className="visually-hidden" tabIndex={-1}>
            {t("search:title")}
          </h1>
          <Link
            viewTransition
            to={catalogUrl}
            className={styles.back}
            aria-label={t("search:backToCatalog")}
          >
            <Icon name="layers" size="sm" />
            <span>{t("search:backToCatalog")}</span>
          </Link>
          <Link
            className={styles.compare}
            viewTransition
            to={`/search?${compareParams}`}
            aria-label={t("search:lab.compareLink")}
          >
            <Icon name="compare" size="sm" />
            <span>{t("search:lab.compareLink")}</span>
          </Link>
        </section>
      )}
      {term && loading === "skeleton" && !result.data && !result.isError && (
        <div className={styles.pending}>
          <ProgressBar label={t("search:searching", { query: term })} />
          <div className={styles.placeholder} aria-hidden="true">
            {[0, 1, 2].map((row) => (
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
        <Results key={result.data.search_id} result={result.data} reveal={loading === "skeleton"} />
      )}
      <span role="status" className="visually-hidden">
        {result.data &&
          t("search:completed", { query: result.data.query, count: result.data.available_count })}
      </span>
    </div>
  )
}
