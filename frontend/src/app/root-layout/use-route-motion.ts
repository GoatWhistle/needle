import { useEffect, useLayoutEffect, useRef } from "react"
import { useLocation, useViewTransitionState } from "react-router"
import { motionMs, prefersReducedMotion, readEasing, readPixels } from "@/shared/motion"

function enterWithoutSnapshot(back: boolean): Animation | undefined {
  const offset = readPixels("--space-12") * (back ? -1 : 1)
  return document.getElementById("main")?.animate?.(
    [
      { opacity: 0, transform: `translateX(${offset}px)` },
      { opacity: 1, transform: "none" },
    ],
    { duration: motionMs("--dur-base"), easing: readEasing("--ease-out") },
  )
}

export function useRouteMotion(): void {
  const { pathname } = useLocation()
  const transitioning = useViewTransitionState(pathname)
  const previous = useRef({ pathname, index: Number(history.state?.idx ?? 0) })
  const instant = useRef(false)
  const fallback = useRef<Animation | undefined>(undefined)
  useEffect(() => {
    const remember = (event: Event) => {
      instant.current = event.type === "keydown"
    }
    document.addEventListener("keydown", remember, true)
    document.addEventListener("pointerdown", remember, true)
    return () => {
      document.removeEventListener("keydown", remember, true)
      document.removeEventListener("pointerdown", remember, true)
      fallback.current?.cancel()
      delete document.documentElement.dataset.routeTransition
    }
  }, [])
  useLayoutEffect(() => {
    const root = document.documentElement
    const index = Number(history.state?.idx ?? previous.current.index)
    const back = index < previous.current.index
    const direction = back ? "back" : "forward"
    const skip = instant.current || prefersReducedMotion()
    if (transitioning) root.dataset.routeTransition = skip ? "instant" : direction
    else delete root.dataset.routeTransition
    if (previous.current.pathname === pathname) return
    previous.current = { pathname, index }
    fallback.current?.cancel()
    instant.current = false
    if (!transitioning && !skip) fallback.current = enterWithoutSnapshot(back)
  }, [pathname, transitioning])
}
