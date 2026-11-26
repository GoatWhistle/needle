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
      hasDemoStorefront
        ? { index: true, loader: () => redirect("/demo") }
        : { index: true, lazy: lazyPage(() => import("@/pages/home/home-page"), "HomePage") },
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
