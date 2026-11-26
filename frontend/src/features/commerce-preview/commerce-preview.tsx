import { useEffect, useRef, useState } from "react"
import { useLocation, useNavigate } from "react-router"
import { useLocale, useTranslation } from "@/shared/i18n"
import { useLoadingIndicator } from "@/shared/motion"
import { useTheme } from "@/shared/theme"
import { ErrorState, ProgressBar } from "@/shared/ui"
import styles from "./commerce-preview.module.css"

export interface CommercePreviewProps {
  readonly mode: "commerce" | "storefront"
  readonly initialQuery?: string
}

export function CommercePreview({ mode, initialQuery }: CommercePreviewProps) {
  const { t } = useTranslation()
  const { locale } = useLocale()
  const { theme } = useTheme()
  const route = useLocation()
  const navigate = useNavigate()
  const [source] = useState(() => {
    const path = import.meta.env.DEV ? `/__design/${mode}` : "/__design/storefront.html"
    const params = new URLSearchParams(mode === "storefront" ? route.search : "")
    if (mode === "commerce" && initialQuery) params.set("q", initialQuery)
    params.set("locale", locale)
    params.set("theme", theme)
    return `${path}?${params}`
  })
  const [state, setState] = useState<"pending" | "ready" | "unavailable">("pending")
  const pending = state === "pending"
  const indicator = useLoadingIndicator({ pending, hasData: false })
  const frame = useRef<HTMLIFrameElement>(null)
  useEffect(() => {
    const receive = (event: MessageEvent) => {
      if (event.origin !== location.origin || event.source !== frame.current?.contentWindow) return
      if (event.data?.type === "needle:ready") {
        setState("ready")
        return
      }
      if (
        mode !== "storefront" ||
        event.data?.type !== "needle:query" ||
        typeof event.data.search !== "string"
      )
        return
      const search = new URLSearchParams(event.data.search).toString()
      if (search !== route.search.slice(1))
        void navigate({ pathname: route.pathname, search }, { preventScrollReset: true })
    }
    window.addEventListener("message", receive)
    if (mode === "storefront") {
      frame.current?.contentWindow?.postMessage(
        { type: "needle:restore", search: route.search },
        location.origin,
      )
    }
    return () => window.removeEventListener("message", receive)
  }, [mode, navigate, route.pathname, route.search])
  useEffect(() => {
    frame.current?.contentWindow?.postMessage(
      { type: "needle:configure", locale, theme },
      location.origin,
    )
  }, [locale, theme])
  if (state === "unavailable") {
    return (
      <ErrorState title={t("design:commerceUnavailable")} onRetry={() => setState("pending")} />
    )
  }
  return (
    <div className={styles.preview} data-mode={mode}>
      {pending && indicator === "skeleton" && (
        <div className={styles.loading}>
          <ProgressBar label={t("design:catalogueLoading")} />
        </div>
      )}
      <iframe
        ref={frame}
        className={styles.frame}
        data-mode={mode}
        src={source}
        aria-busy={pending}
        title={mode === "storefront" ? t("home:demo.title") : t("design:chapters.commerce")}
        onLoad={() => {
          if (
            !frame.current?.contentDocument?.documentElement.hasAttribute("data-catalogue-ready")
          ) {
            setState("unavailable")
            return
          }
          setState("ready")
          frame.current.contentWindow?.postMessage(
            { type: "needle:configure", locale, theme },
            location.origin,
          )
        }}
      />
    </div>
  )
}
