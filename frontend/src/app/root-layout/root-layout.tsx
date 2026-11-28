import { useState } from "react"
import { Outlet, ScrollRestoration, useMatch, useSearchParams } from "react-router"
import { hasDemoStorefront } from "@/features/commerce-preview"
import { useDemoRequest } from "@/shared/demo-layer"
import { useTranslation } from "@/shared/i18n"
import { AppHeader } from "../app-header/app-header"
import { StoreFooter } from "../store-footer/store-footer"
import styles from "./root-layout.module.css"
import { useRouteFocus } from "./use-route-focus"
import { useRouteMotion } from "./use-route-motion"

export function RootLayout() {
  const { t } = useTranslation()
  const storefront = useMatch("/demo")
  const buyer = useMatch("/search")
  const [searchHost, setSearchHost] = useState<HTMLDivElement | null>(null)
  const [params] = useSearchParams()
  useDemoRequest(params.get("demo"))
  useRouteFocus()
  useRouteMotion()
  return (
    <div className={styles.shell} data-storefront={Boolean(storefront) && hasDemoStorefront}>
      <a className={styles.skip} href="#main">
        {t("common:shell.skip")}
      </a>
      <AppHeader searchRef={setSearchHost} />
      <main id="main" data-preference-content tabIndex={-1} className={styles.main}>
        <Outlet context={searchHost} />
      </main>
      {buyer && <StoreFooter />}
      <ScrollRestoration />
    </div>
  )
}
