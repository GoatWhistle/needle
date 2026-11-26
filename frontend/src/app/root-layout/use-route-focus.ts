import { useEffect, useRef } from "react"
import { useLocation } from "react-router"

export function useRouteFocus(): void {
  const { pathname, hash } = useLocation()
  const previous = useRef<string | null>(null)
  useEffect(() => {
    const changed = previous.current !== null && previous.current !== pathname
    previous.current = pathname
    if (!changed) return
    const frame = window.requestAnimationFrame(() => {
      const anchor = document.getElementById(hash.slice(1))
      const main = document.getElementById("main")
      const target = anchor ?? main?.querySelector<HTMLElement>("h1") ?? main
      if (target && anchor && !target.hasAttribute("tabindex")) target.tabIndex = -1
      target?.focus({ preventScroll: true })
    })
    return () => window.cancelAnimationFrame(frame)
  }, [pathname, hash])
}
