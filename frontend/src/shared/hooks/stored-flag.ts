import { useSyncExternalStore } from "react"

export function createStoredFlag(key: string, fallback: boolean) {
  const changed = `${key}:changed`
  let memory: boolean | undefined

  function read() {
    if (memory !== undefined) return memory
    try {
      const stored = localStorage.getItem(key)
      return stored === null ? fallback : stored === "true"
    } catch {
      return fallback
    }
  }

  function subscribe(notify: () => void) {
    function storage(event: StorageEvent) {
      if (event.key === key || event.key === null) {
        memory = undefined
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

  function set(value: boolean) {
    try {
      localStorage.setItem(key, String(value))
      memory = undefined
    } catch {
      memory = value
    }
    window.dispatchEvent(new Event(changed))
  }

  return {
    set,
    use: () => useSyncExternalStore(subscribe, read),
  }
}
