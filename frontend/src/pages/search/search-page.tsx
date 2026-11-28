import { useEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { useOutletContext, useSearchParams } from "react-router"
import { CatalogLanding } from "@/features/catalog-browse/catalog-landing"
import { CatalogShortcuts } from "@/features/catalog-browse/catalog-shortcuts"
import { buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { SearchForm } from "@/features/catalog-search/search-form"
import { VoiceButton, type VoiceButtonHandle } from "@/features/voice-input"
import { useDemoRequest } from "@/shared/demo-layer"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { prefersReducedMotion } from "@/shared/motion"
import type { SearchComboboxHandle } from "@/shared/ui/forms/search-combobox/search-combobox"
import { SearchAnswer, useAnswer } from "./search-answer"
import styles from "./search-page.module.css"
import { SearchStart } from "./search-start"
import { useSearchFieldHost } from "./use-search-field-host"

export function SearchPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("search:title"))
  const [params, setParams] = useSearchParams()
  const searchHost = useOutletContext<HTMLDivElement | null>()
  const queryControl = useRef<SearchComboboxHandle>(null)
  const voiceControl = useRef<VoiceButtonHandle>(null)
  const legacy = (params.get("compare") ?? "").trim().slice(0, 256)
  const term = (params.get("q") ?? "").trim() || legacy
  const literal = params.get("literal") === "1"
  const customerId = buyerProfileId(params)
  const catalogue = params.get("view") === "catalog"
  const catalogueParams = new URLSearchParams({ view: "catalog" })
  if (customerId !== null) catalogueParams.set("profile", String(customerId))
  const catalogUrl = `/search?${catalogueParams}`
  const [value, setValue] = useState(term)
  const [voicePreview, setVoicePreview] = useState<string | null>(null)
  useEffect(() => setValue(term), [term])
  useDemoRequest(legacy ? "1" : null)
  const result = useAnswer(term, customerId, literal)
  const home = !term && !catalogue
  const [heroSlot, setHeroSlot] = useState<HTMLDivElement | null>(null)
  const field = useSearchFieldHost(home ? heroSlot : searchHost, () =>
    queryControl.current?.restoreFocus(),
  )
  function updateDraft(query: string) {
    voiceControl.current?.cancel()
    setValue(query)
  }
  function submit(query: string) {
    field.keepFocus()
    updateDraft(query)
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
      size={home ? "large" : "regular"}
      placeholder={t(home ? "search:start.placeholder" : "search:placeholder")}
      value={voicePreview?.slice(0, 256) ?? value}
      onChange={updateDraft}
      onSearch={submit}
      pending={result.isFetching && value.trim() === term}
      endSlot={
        <VoiceButton
          ref={voiceControl}
          onPreview={setVoicePreview}
          onTranscript={(query) => queryControl.current?.submitQuery(query)}
        />
      }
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
      {createPortal(form, field.host)}
      {home && (
        <SearchStart
          catalogUrl={catalogUrl}
          customerId={customerId}
          fieldRef={setHeroSlot}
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
        <h1 className="visually-hidden" tabIndex={-1}>
          {t("search:title")}
        </h1>
      )}
      <SearchAnswer
        term={term}
        customerId={customerId}
        result={result}
        comparedInitially={legacy || null}
      />
    </div>
  )
}
