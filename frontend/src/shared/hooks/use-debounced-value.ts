import { useEffect, useState } from "react"
import { type DurationToken, motionMs } from "../motion/css-tokens"

export function useDebouncedValue<T>(value: T, delay: DurationToken): T {
  const [settled, setSettled] = useState(value)
  useEffect(() => {
    const timer = window.setTimeout(() => setSettled(value), motionMs(delay))
    return () => window.clearTimeout(timer)
  }, [value, delay])
  return settled
}
