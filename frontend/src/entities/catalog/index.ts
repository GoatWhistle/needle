import { api, type components, unwrap } from "@/shared/api"

export type Product = components["schemas"]["ProductSchema"]
export type SearchResult = components["schemas"]["SearchResponse"]
export type ResultGroup = components["schemas"]["GroupSchema"]

export function suggest(q: string, signal: AbortSignal) {
  return unwrap(api.GET("/api/v1/suggest", { params: { query: { q, limit: 5 } }, signal }))
}

let session: string | undefined
const storageKey = "needle.buyer.session"
function buyerSession() {
  if (session) return session
  session = crypto.randomUUID()
  try {
    const stored = sessionStorage.getItem(storageKey)
    if (stored && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(stored)) session = stored
    else sessionStorage.setItem(storageKey, session)
  } catch {
    return session
  }
  return session
}

export function search(query: string) {
  return unwrap(
    api.POST("/api/v1/search", { body: { query, session_id: buyerSession(), engine: "smart" } }),
  )
}

export function recordClick(searchId: string, familyId: number) {
  return unwrap(
    api.POST("/api/v1/search/{search_id}/interaction", {
      params: { path: { search_id: searchId } },
      body: { family_id: familyId, action: "click" },
    }),
  )
}
