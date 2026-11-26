import { type PointerEvent, useRef } from "react"
import {
  type PreferenceKind,
  type PreferenceOrigin,
  transitionPreference,
} from "./preference-transition"

export function usePreferenceTransition(kind: PreferenceKind) {
  const origin = useRef<PreferenceOrigin | undefined>(undefined)
  return {
    onPointerDownCapture: (event: PointerEvent<HTMLElement>) => {
      origin.current = { x: event.clientX, y: event.clientY }
    },
    onKeyDownCapture: () => {
      origin.current = undefined
    },
    run: (change: () => void) => {
      const pointer = origin.current
      origin.current = undefined
      void transitionPreference(kind, change, pointer)
    },
  }
}
