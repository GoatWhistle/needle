import { expect, test } from "@playwright/test"

test("page transitions follow history and keep deep links usable", async ({ page }) => {
  await page.goto("/design-system#feedback")
  await page.locator("#feedback").waitFor()
  const root = page.locator("html")
  await page.evaluate(() => {
    const root = document.documentElement
    const observer = new MutationObserver(() => {
      const direction = root.dataset.routeTransition
      if (direction) root.dataset.observedRoute = direction
    })
    observer.observe(root, { attributes: true, attributeFilter: ["data-route-transition"] })
  })
  await page.locator('a[href="/design-system/example/404"]').click()
  await expect(page).toHaveURL(/\/design-system\/example\/404$/)
  await expect(root).toHaveAttribute("data-observed-route", "forward")
  await expect(root).not.toHaveAttribute("data-route-transition")
  await page.goBack()
  await expect(page).toHaveURL(/\/design-system#feedback$/)
  await expect(root).toHaveAttribute("data-observed-route", "back")
  await expect(page.locator("#feedback")).toBeInViewport()
  await expect(root).not.toHaveAttribute("data-route-transition")
  await page.goForward()
  await expect(root).toHaveAttribute("data-observed-route", "forward")
  await expect(page.locator("main h1")).toBeFocused()
})

test("chapter anchors give keyboard focus to the destination heading", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" })
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto("/design-system")
  const link = page.locator('nav a[href="#motion"]')
  await link.focus()
  await link.press("Enter")
  await expect(page).toHaveURL(/#motion$/)
  await expect(page.locator("#motion h2")).toBeFocused()
  await expect(link).toHaveAttribute("aria-current", "location")
  await page.goBack()
  await expect(page).toHaveURL(/\/design-system$/)
})
