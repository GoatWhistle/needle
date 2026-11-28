import { api, type components, type paths, unwrap } from "@/shared/api"

export type Product = components["schemas"]["ProductSchema"]
export type SearchResult = components["schemas"]["SearchResponse"]
export type ResultGroup = components["schemas"]["GroupSchema"]

export function suggest(q: string, signal: AbortSignal) {
  return unwrap(api.GET("/api/v1/suggest", { params: { query: { q, limit: 5 } }, signal }))
}

const sessions = new Map<number | null, string>()

function buyerSession(customerId: number | null) {
  const known = sessions.get(customerId)
  if (known) return known
  const key = customerId === null ? "needle.buyer.session" : `needle.buyer.session.${customerId}`
  let session: string = crypto.randomUUID()
  try {
    const stored = sessionStorage.getItem(key)
    if (stored && /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(stored)) session = stored
    else sessionStorage.setItem(key, session)
  } catch {
    sessions.set(customerId, session)
    return session
  }
  sessions.set(customerId, session)
  return session
}

export function profiles(signal: AbortSignal) {
  return unwrap(api.GET("/api/v1/profiles", { signal }))
}

export function search(query: string, customerId: number | null = null, literal = false) {
  return unwrap(
    api.POST("/api/v1/search", {
      body: {
        query,
        use_model: true,
        literal,
        session_id: buyerSession(customerId),
        engine: "smart",
        customer_id: customerId,
      },
    }),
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

export function storePreview(query: string, customerId: number | null, signal: AbortSignal) {
  return unwrap(
    api.GET("/api/v1/store/preview", {
      params: { query: { q: query, customer_id: customerId } },
      signal,
    }),
  )
}

export function previewSearch(
  query: string,
  customerId: number | null,
  signal: AbortSignal,
  engine: "smart" | "baseline" = "smart",
) {
  return unwrap(
    api.POST("/api/v1/evaluation/search", {
      body: { query, customer_id: customerId, engine, use_model: false, literal: false },
      signal,
    }),
  )
}

export async function compareSearch(query: string, customerId: number | null, signal: AbortSignal) {
  const [baseline, smart] = await Promise.all([
    previewSearch(query, customerId, signal, "baseline"),
    previewSearch(query, customerId, signal),
  ])
  return { baseline, smart }
}

export function familyPositions(
  familyId: number,
  attribute: string,
  value: string,
  limit: number,
  offset: number,
  signal: AbortSignal,
) {
  return unwrap(
    api.GET("/api/v1/families/{family_id}/positions", {
      params: {
        path: { family_id: familyId },
        query: { limit, offset, ...(attribute && value ? { attribute, value } : {}) },
      },
      signal,
    }),
  )
}

export type CatalogCard = components["schemas"]["CatalogCardSchema"]
type BrowseParams = NonNullable<paths["/api/v1/catalog"]["get"]["parameters"]["query"]>
export type CatalogOrder = NonNullable<BrowseParams["order"]>

export function browseCatalog(
  offset: number,
  order: CatalogOrder,
  customerId: number | null,
  signal: AbortSignal,
) {
  return unwrap(
    api.GET("/api/v1/catalog", {
      params: {
        query: {
          offset,
          order,
          limit: 16,
          ...(customerId === null ? {} : { customer_id: customerId }),
        },
      },
      signal,
    }),
  )
}

export function modelStatus(signal: AbortSignal) {
  return unwrap(api.GET("/api/v1/model-status", { signal }))
}

export function searchAlternatives(q: string, customerId: number | null, signal: AbortSignal) {
  return unwrap(
    api.GET("/api/v1/search/alternatives", {
      params: { query: { q, ...(customerId === null ? {} : { customer_id: customerId }) } },
      signal,
    }),
  )
}
