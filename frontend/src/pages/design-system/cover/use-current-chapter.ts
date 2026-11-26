import { useEffect, useState } from "react"

export function useCurrentChapter(ids: readonly string[]) {
  const [current, setCurrent] = useState<string>()
  useEffect(() => {
    const sections = ids.flatMap((id) => {
      const element = document.getElementById(id)
      return element ? [element] : []
    })
    let frame = 0
    const update = () => {
      frame = 0
      const threshold = window.innerHeight * 0.24
      let selected: string | undefined
      let lastTop = Number.NEGATIVE_INFINITY
      for (const section of sections) {
        const top = section.getBoundingClientRect().top
        if (top > threshold) break
        if (top > lastTop || location.hash === `#${section.id}`) selected = section.id
        lastTop = top
      }
      setCurrent(selected)
    }
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update)
    }
    update()
    window.addEventListener("scroll", schedule, { passive: true })
    window.addEventListener("resize", schedule)
    window.addEventListener("hashchange", schedule)
    return () => {
      window.removeEventListener("scroll", schedule)
      window.removeEventListener("resize", schedule)
      window.removeEventListener("hashchange", schedule)
      cancelAnimationFrame(frame)
    }
  }, [ids])
  useEffect(() => {
    if (!current) return
    const link = document.querySelector<HTMLAnchorElement>(
      `nav a[aria-current="location"][href="#${current}"]`,
    )
    const rail = link?.closest<HTMLElement>("[data-axis]")
    if (!rail || !link) return
    const viewport = rail.getBoundingClientRect()
    const item = link.getBoundingClientRect()
    const inline = rail.dataset.axis === "inline"
    const before = inline ? item.left - viewport.left : item.top - viewport.top
    const after = inline ? item.right - viewport.right : item.bottom - viewport.bottom
    const offset = Math.min(0, before) || Math.max(0, after)
    if (inline) rail.scrollLeft += offset
    else rail.scrollTop += offset
  }, [current])
  return current
}
