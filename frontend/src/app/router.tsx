import { createBrowserRouter, redirect } from "react-router"
import { hasDemoStorefront } from "@/features/commerce-preview"
import { lazyPage } from "./lazy-page"
import { RootError } from "./root-error/root-error"
import { RootLayout } from "./root-layout/root-layout"
import { RouteFallback } from "./route-fallback/route-fallback"

export const router = createBrowserRouter([
  {
    element: <RootLayout />,
    errorElement: <RootError />,
    hydrateFallbackElement: <RouteFallback />,
    children: [
      { index: true, loader: ({ request }) => redirect(`/search${new URL(request.url).search}`) },
      { path: "search", lazy: lazyPage(() => import("@/pages/search/search-page"), "SearchPage") },
      {
        path: "staff",
        lazy:
          import.meta.env.VITE_TEAM_WORKSPACE === "true"
            ? lazyPage(() => import("@/pages/staff/staff-page"), "StaffPage")
            : lazyPage(() => import("@/pages/staff/shopper-report"), "ShopperReport"),
      },
      ...(hasDemoStorefront
        ? [
            {
              path: "demo",
              lazy: lazyPage(() => import("@/pages/storefront/storefront-page"), "StorefrontPage"),
            },
          ]
        : []),
      {
        path: "design-system",
        lazy: lazyPage(
          () => import("@/pages/design-system/design-system-page"),
          "DesignSystemPage",
        ),
      },
      {
        path: "*",
        lazy: lazyPage(() => import("@/pages/not-found/not-found-page"), "NotFoundPage"),
      },
    ],
  },
])
