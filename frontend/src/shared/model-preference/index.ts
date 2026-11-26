import { useSyncExternalStore } from "react"

const storageKey = "needle.use-model"
const changed = "needle:model-preference"
let memoryPreference: boolean | undefined

function readPreference() {
  if (memoryPreference !== undefined) return memoryPreference
  try {
    return localStorage.getItem(storageKey) !== "false"
  } catch {
    return true
  }
}

function subscribe(notify: () => void) {
  function storage(event: StorageEvent) {
    if (event.key === storageKey || event.key === null) {
      memoryPreference = undefined
      notify()
    }
  }
  window.addEventListener("storage", storage)
  window.addEventListener(changed, notify)
  return () => {
    window.removeEventListener("storage", storage)
    window.removeEventListener(changed, notify)
  }
}

export function setModelPreference(enabled: boolean) {
  try {
    localStorage.setItem(storageKey, String(enabled))
    memoryPreference = undefined
  } catch {
    memoryPreference = enabled
  }
  window.dispatchEvent(new Event(changed))
}

export function useModelPreference() {
  return useSyncExternalStore(subscribe, readPreference)
}
