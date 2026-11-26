import { useEffect } from "react"
import { motionMs, prefersReducedMotion, readEasing, readPixels } from "@/shared/motion"

export function useChapterArrival(ids: readonly string[]): void {
  useEffect(() => {
    let frame = 0
    let cue: Animation | undefined
    const arrive = (event: MouseEvent) => {
      if (
        event.defaultPrevented ||
        event.button !== 0 ||
        event.ctrlKey ||
        event.metaKey ||
        event.shiftKey ||
        event.altKey ||
        !(event.target instanceof Element)
      )
        return
      const link = event.target.closest<HTMLAnchorElement>('a[href^="#"]')
      if (!link || !ids.includes(link.hash.slice(1))) return
      const heading = document.getElementById(link.hash.slice(1))?.querySelector("h2")
      if (!heading) return
      cancelAnimationFrame(frame)
      cue?.cancel()
      const direction = heading.getBoundingClientRect().top < 0 ? -1 : 1
      frame = requestAnimationFrame(() => {
        if (location.hash !== link.hash) return
        if (event.detail === 0) {
          heading.tabIndex = -1
          heading.focus({ preventScroll: true })
        } else if (!prefersReducedMotion()) {
          const offset = readPixels("--shift-rise") * direction
          cue = heading.animate?.(
            [
              { opacity: 0.4, transform: `translateY(${offset}px)` },
              { opacity: 1, transform: "none" },
            ],
            { duration: motionMs("--dur-fast"), easing: readEasing("--ease-out") },
          )
        }
      })
    }
    document.addEventListener("click", arrive)
    return () => {
      document.removeEventListener("click", arrive)
      cancelAnimationFrame(frame)
      cue?.cancel()
    }
  }, [ids])
}
