import { createBrowserRouter, redirect } from "react-router"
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
      { path: "staff", lazy: lazyPage(() => import("@/pages/staff/staff-page"), "StaffPage") },
      {
        path: "*",
        lazy: lazyPage(() => import("@/pages/not-found/not-found-page"), "NotFoundPage"),
      },
    ],
  },
])
