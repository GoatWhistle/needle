import { act, renderHook } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { setModelPreference, useModelPreference } from "@/shared/model-preference"

describe("model preference", () => {
  it("uses a persisted opt-out on the first render of every consumer", () => {
    localStorage.setItem("needle.use-model", "false")
    const search = renderHook(useModelPreference)
    const analysis = renderHook(useModelPreference)
    expect(search.result.current).toBe(false)
    expect(analysis.result.current).toBe(false)
    act(() => setModelPreference(true))
    expect(search.result.current).toBe(true)
    expect(analysis.result.current).toBe(true)
    expect(localStorage.getItem("needle.use-model")).toBe("true")
    act(() => {
      localStorage.setItem("needle.use-model", "false")
      window.dispatchEvent(new StorageEvent("storage", { key: "needle.use-model" }))
    })
    expect(search.result.current).toBe(false)
    expect(analysis.result.current).toBe(false)
  })

  it("keeps opt-out active for this document when storage is read-only", () => {
    const mounted = renderHook(useModelPreference)
    const write = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("Storage unavailable")
    })
    try {
      act(() => setModelPreference(false))
      expect(mounted.result.current).toBe(false)
    } finally {
      write.mockRestore()
      act(() => setModelPreference(true))
    }
  })
})
