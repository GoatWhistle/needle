import { useEffect } from "react"
import { createStoredFlag } from "../hooks/stored-flag"

const layer = createStoredFlag("needle.demo-layer", false)

export const setDemoLayer = layer.set
export const useDemoLayer = layer.use

const requests: Readonly<Record<string, boolean>> = { "1": true, "0": false }

export function useDemoRequest(value: string | null) {
  useEffect(() => {
    const requested = value === null ? undefined : requests[value]
    if (requested !== undefined) setDemoLayer(requested)
  }, [value])
}
