import { flushSync } from "react-dom"
import { motionMs, readEasing } from "./css-tokens"
import { prefersReducedMotion } from "./use-reduced-motion"

export type PreferenceKind = "theme" | "locale"
export interface PreferenceOrigin {
  readonly x: number
  readonly y: number
}

let sequence = 0
const latest: Record<PreferenceKind, number> = { theme: 0, locale: 0 }
let active: ViewTransition | undefined
let reveal: Animation | undefined

function cancelReveal(): void {
  reveal?.cancel()
  reveal = undefined
}

function commitPreference(change: () => void): void {
  const left = window.scrollX
  const top = window.scrollY
  flushSync(change)
  if (window.scrollX !== left || window.scrollY !== top)
    window.scrollTo({ left, top, behavior: "instant" })
}

function animateReveal(origin: PreferenceOrigin): void {
  const root = document.documentElement
  const radius = Math.hypot(
    Math.max(origin.x, innerWidth - origin.x),
    Math.max(origin.y, innerHeight - origin.y),
  )
  root.dataset.preferenceReveal = "true"
  try {
    reveal = root.animate(
      {
        clipPath: [
          `circle(0px at ${origin.x}px ${origin.y}px)`,
          `circle(${radius}px at ${origin.x}px ${origin.y}px)`,
        ],
      },
      {
        duration: motionMs("--dur-theme-change"),
        easing: readEasing("--ease-out"),
        pseudoElement: "::view-transition-new(root)",
        fill: "both",
      },
    )
  } catch {
    delete root.dataset.preferenceReveal
  }
}

export async function transitionPreference(
  kind: PreferenceKind,
  change: () => void,
  origin?: PreferenceOrigin,
): Promise<void> {
  const owner = ++sequence
  latest[kind] = owner
  active?.skipTransition()
  cancelReveal()
  active = undefined
  const root = document.documentElement
  delete root.dataset.preferenceReveal
  delete root.dataset.preferenceTransition
  if (!origin || prefersReducedMotion()) {
    commitPreference(change)
    return
  }
  if (typeof document.startViewTransition !== "function") {
    commitPreference(change)
    const content = document.querySelector<HTMLElement>("[data-preference-content]")
    reveal = content?.animate?.([{ opacity: 0.55 }, { opacity: 1 }], {
      duration: motionMs(kind === "theme" ? "--dur-theme-change" : "--dur-locale-change"),
      easing: readEasing("--ease-out"),
    })
    return
  }
  let applied = false
  const commit = () => {
    if (latest[kind] !== owner || applied) return
    applied = true
    commitPreference(change)
  }
  root.dataset.preferenceTransition = kind
  let timer: number | undefined
  try {
    const transition = document.startViewTransition(commit)
    active = transition
    void transition.finished.catch(() => undefined)
    timer = window.setTimeout(
      () => transition.skipTransition(),
      motionMs("--view-transition-limit"),
    )
    await transition.ready
    if (owner === sequence && kind === "theme" && typeof root.animate === "function")
      animateReveal(origin)
    await transition.finished
  } catch {
    commit()
  } finally {
    window.clearTimeout(timer)
    if (owner === sequence) {
      cancelReveal()
      active = undefined
      delete root.dataset.preferenceReveal
      delete root.dataset.preferenceTransition
    }
  }
}
