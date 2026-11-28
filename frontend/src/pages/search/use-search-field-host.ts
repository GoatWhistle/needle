import { useLayoutEffect, useRef, useState } from "react"

export function useSearchFieldHost(target: HTMLElement | null, restoreFocus: () => void) {
  const [host] = useState(() => {
    const element = document.createElement("div")
    element.dataset.searchField = ""
    return element
  })
  const focused = useRef<HTMLElement | null>(null)
  const restore = useRef(restoreFocus)
  restore.current = restoreFocus
  useLayoutEffect(() => () => host.remove(), [host])
  useLayoutEffect(() => {
    if (!target || host.parentElement === target) return
    target.appendChild(host)
    const element = focused.current
    focused.current = null
    if (element instanceof HTMLInputElement) restore.current()
    else element?.focus({ preventScroll: true })
  }, [host, target])
  function keepFocus() {
    const element = document.activeElement
    focused.current = element instanceof HTMLElement && host.contains(element) ? element : null
  }
  return { host, keepFocus }
}
