import { expect, test } from "@playwright/test"

for (const axis of ["inline", "block"] as const) {
  test(`vertical wheel input reaches the page when the ${axis} analytics table reaches its edge`, async ({
    page,
  }) => {
    test.skip(!process.env.E2E_BASE_URL, "Requires a running analytics backend")
    await page.goto("/staff")
    const table = page.locator(`main [data-axis="${axis}"]`).first()
    await expect(table).toBeVisible()
    await table.evaluate((element) => {
      element.scrollIntoView({ block: "center", behavior: "instant" })
      element.scrollTop = element.scrollHeight
    })
    await table.hover()
    const before = await page.evaluate(() => window.scrollY)
    await page.mouse.wheel(0, 240)
    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(before)
  })
}
