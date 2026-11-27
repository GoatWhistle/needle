import { useEffect, useRef } from "react"
import { useLocation } from "react-router"

export function useRouteFocus(): void {
  const { pathname, hash } = useLocation()
  const previous = useRef<{ pathname: string; hash: string } | null>(null)
  useEffect(() => {
    const prior = previous.current
    previous.current = { pathname, hash }
    if (prior?.pathname === pathname && prior.hash === hash) return
    if (prior === null && !hash) return
    const frame = window.requestAnimationFrame(() => {
      const anchor = document.getElementById(hash.slice(1))
      const main = document.getElementById("main")
      const target =
        anchor === main ? main : (anchor?.querySelector<HTMLElement>("h1, h2") ?? anchor)
      const destination = target ?? main?.querySelector<HTMLElement>("h1") ?? main
      if (destination && !destination.hasAttribute("tabindex")) destination.tabIndex = -1
      destination?.focus({ preventScroll: true })
    })
    return () => window.cancelAnimationFrame(frame)
  }, [pathname, hash])
}
