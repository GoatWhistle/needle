import type { Location } from "react-router"

export function searchKeyOf(location: Location): string {
  const state: unknown = location.state
  if (state && typeof state === "object" && "searchKey" in state) {
    if (typeof state.searchKey === "string") return state.searchKey
  }
  return location.key
}
