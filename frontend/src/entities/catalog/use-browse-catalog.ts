import { useInfiniteQuery } from "@tanstack/react-query"
import { browseCatalog, type CatalogOrder } from "./index"

export function useBrowseCatalog(order: CatalogOrder, customerId: number | null) {
  return useInfiniteQuery({
    queryKey: ["catalog-browse", order, customerId],
    initialPageParam: 0,
    queryFn: ({ pageParam, signal }) => browseCatalog(pageParam, order, customerId, signal),
    getNextPageParam: (last, _pages, offset) => {
      const next = offset + last.items.length
      return last.items.length > 0 && next < last.total ? next : undefined
    },
    staleTime: Infinity,
  })
}
