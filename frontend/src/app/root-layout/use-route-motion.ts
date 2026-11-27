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

function routeSurface(pathname: string, search: string) {
  if (pathname !== "/search") return pathname
  const params = new URLSearchParams(search)
  if (params.get("q")?.trim()) return "/search/results"
  if (params.get("view") === "catalog") return "/search/catalog"
  return params.get("compare")?.trim() ? "/search/comparison" : "/search"
}

export function useRouteMotion(): void {
  const { pathname, search } = useLocation()
  const surface = routeSurface(pathname, search)
  const index = Number(history.state?.idx ?? 0)
  const transitioning = useViewTransitionState(pathname)
  const previous = useRef({ surface, index })
  const instant = useRef(false)
  const fallback = useRef<Animation | undefined>(undefined)
  useEffect(() => {
    const remember = (event: Event) => {
      instant.current = event.type === "keydown"
      document.documentElement.dataset.inputModality = instant.current ? "keyboard" : "pointer"
    }
    document.addEventListener("keydown", remember, true)
    document.addEventListener("pointerdown", remember, true)
    return () => {
      document.removeEventListener("keydown", remember, true)
      document.removeEventListener("pointerdown", remember, true)
      fallback.current?.cancel()
      delete document.documentElement.dataset.routeTransition
      delete document.documentElement.dataset.inputModality
    }
  }, [])
  useLayoutEffect(() => {
    const root = document.documentElement
    const back = index < previous.current.index
    const direction = back ? "back" : "forward"
    const skip = instant.current || prefersReducedMotion()
    if (transitioning) root.dataset.routeTransition = skip ? "instant" : direction
    else delete root.dataset.routeTransition
    const changed = previous.current.surface !== surface
    previous.current = { surface, index }
    if (!changed) return
    fallback.current?.cancel()
    instant.current = false
    if (!transitioning && !skip) fallback.current = enterWithoutSnapshot(back)
  }, [surface, index, transitioning])
}
