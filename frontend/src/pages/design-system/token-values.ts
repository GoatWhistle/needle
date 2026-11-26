import { useEffect, useState } from "react"
import { useReducedMotion } from "@/shared/motion"
import { useTheme } from "@/shared/theme"

export type SpecimenToken = `--${string}`

export function tokenVar(token: SpecimenToken): string {
  return `var(${token})`
}

export function useTokenValues(tokens: readonly SpecimenToken[]): ReadonlyMap<string, string> {
  const { theme } = useTheme()
  const reduced = useReducedMotion()
  const [values, setValues] = useState<ReadonlyMap<string, string>>(new Map())
  // biome-ignore lint/correctness/useExhaustiveDependencies: Theme and motion settings change computed token values.
  useEffect(() => {
    const css = getComputedStyle(document.documentElement)
    setValues(new Map(tokens.map((token) => [token, css.getPropertyValue(token).trim()])))
  }, [tokens, theme, reduced])
  return values
}
