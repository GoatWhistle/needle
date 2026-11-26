import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { transitionPreference } from "@/shared/motion/preference-transition"
import {
  applyMotionTokens,
  resetMotionEnvironment,
  setReducedMotion,
} from "../../setup/motionEnvironment"

beforeEach(() => {
  applyMotionTokens()
  setReducedMotion(false)
})

afterEach(() => {
  Reflect.deleteProperty(document, "startViewTransition")
  Reflect.deleteProperty(document.documentElement, "animate")
  resetMotionEnvironment()
})

function installTransition(start: (change: () => void) => unknown) {
  Object.defineProperty(document, "startViewTransition", { configurable: true, value: start })
}

function finishedTransition() {
  return {
    ready: Promise.resolve(),
    finished: Promise.resolve(),
    updateCallbackDone: Promise.resolve(),
    skipTransition: vi.fn(),
  }
}

describe("preference transitions", () => {
  it("applies keyboard and programmatic changes without starting a snapshot", async () => {
    const start = vi.fn()
    installTransition(start)
    const change = vi.fn()
    await transitionPreference("theme", change)
    expect(change).toHaveBeenCalledOnce()
    expect(start).not.toHaveBeenCalled()
  })

  it("makes reduced motion immediate even with a pointer origin", async () => {
    setReducedMotion(true)
    const start = vi.fn()
    installTransition(start)
    const change = vi.fn()
    await transitionPreference("locale", change, { x: 20, y: 30 })
    expect(change).toHaveBeenCalledOnce()
    expect(start).not.toHaveBeenCalled()
  })

  it("applies the preference when the browser rejects snapshot creation", async () => {
    installTransition(() => {
      throw new Error("Unavailable")
    })
    const change = vi.fn()
    await transitionPreference("theme", change, { x: 20, y: 30 })
    expect(change).toHaveBeenCalledOnce()
    expect(document.documentElement.dataset.preferenceTransition).toBeUndefined()
  })

  it("falls back to the normal transition when radial animation is unsupported", async () => {
    const animate = vi.fn(() => {
      throw new Error("Unsupported pseudo element")
    })
    Object.defineProperty(document.documentElement, "animate", {
      configurable: true,
      value: animate,
    })
    installTransition((change) => {
      change()
      return finishedTransition()
    })
    const change = vi.fn()
    await transitionPreference("theme", change, { x: 20, y: 30 })
    expect(change).toHaveBeenCalledOnce()
    expect(animate).toHaveBeenCalledOnce()
    expect(document.documentElement.dataset.preferenceReveal).toBeUndefined()
  })

  it("does not animate the whole document during a language change", async () => {
    const animate = vi.fn()
    Object.defineProperty(document.documentElement, "animate", {
      configurable: true,
      value: animate,
    })
    installTransition((change) => {
      change()
      return finishedTransition()
    })
    await transitionPreference("locale", vi.fn(), { x: 20, y: 30 })
    expect(animate).not.toHaveBeenCalled()
  })

  it("cancels stale queued changes when an immediate preference supersedes them", async () => {
    let queued = () => {}
    const transition = finishedTransition()
    installTransition((change) => {
      queued = change
      return transition
    })
    const oldChange = vi.fn()
    const newest = vi.fn()
    const pending = transitionPreference("theme", oldChange, { x: 20, y: 30 })
    await transitionPreference("theme", newest)
    queued()
    await pending
    expect(transition.skipTransition).toHaveBeenCalledOnce()
    expect(oldChange).not.toHaveBeenCalled()
    expect(newest).toHaveBeenCalledOnce()
  })

  it("keeps both settings when a different preference interrupts a pending snapshot", async () => {
    let queued = () => {}
    installTransition((change) => {
      queued = change
      return finishedTransition()
    })
    const theme = vi.fn()
    const locale = vi.fn()
    const pending = transitionPreference("theme", theme, { x: 20, y: 30 })
    await transitionPreference("locale", locale)
    queued()
    await pending
    expect(theme).toHaveBeenCalledOnce()
    expect(locale).toHaveBeenCalledOnce()
  })
})
