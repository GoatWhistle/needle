import { expect, test } from "@playwright/test"

test.skip(process.env.E2E_TEAM_WORKSPACE !== "1", "Exercises the local team workspace")

for (const axis of ["inline"] as const) {
  test(`vertical wheel input reaches the page when the ${axis} analytics table reaches its edge`, async ({
    page,
  }) => {
    test.skip(!process.env.E2E_BASE_URL, "Requires a running analytics backend")
    await page.goto("/staff")
    const table = page.locator(`main [data-axis="${axis}"]`).first()
    await expect(table).toBeVisible()
    await table.evaluate((element) => {
      element.scrollIntoView({ block: "center", behavior: "instant" })
    })
    await table.hover()
    const { before, direction } = await table.evaluate((element) => {
      const direction = document.documentElement.scrollHeight - innerHeight - scrollY > 2 ? 1 : -1
      element.scrollTop = direction > 0 ? element.scrollHeight : 0
      return { before: scrollY, direction }
    })
    await page.mouse.wheel(0, direction * 240)
    await expect.poll(() => page.evaluate(() => window.scrollY)).not.toBe(before)
  })
}
