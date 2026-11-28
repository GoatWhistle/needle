import { expect, test } from "@playwright/test"
import ru from "../src/shared/i18n/locales/ru/staff.json" with { type: "json" }

test("staff links open the analyst and published runs and support browser history", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires reports and the proposal queue")
  await page.addInitScript(() => localStorage.setItem("app-locale", "ru"))
  await page.goto("/staff")
  const nav = page.getByRole("navigation", { name: ru.sections })
  const period = page.getByRole("group", { name: ru.filters.period }).getByRole("radio").nth(1)
  await period.check({ force: true })
  await nav.getByRole("link", { name: ru.analyst }).click()
  await expect(page).toHaveURL(/#staff-analyst$/)
  await expect(page.getByRole("button", { name: ru.proposals.analyze })).toBeEnabled()
  await expect(period).toBeChecked()
  await nav.getByRole("link", { name: ru.runsNav }).click()
  await page.getByRole("combobox", { name: ru.evaluation.runPicker }).click()
  await page.getByRole("option").last().click()
  await expect(page.getByRole("columnheader", { name: /BM25/ })).toBeVisible()
  await page.goBack()
  await expect(page.getByRole("heading", { name: ru.reviewQueue })).toBeVisible()
  await page.reload()
  await expect(nav.getByRole("link", { name: ru.analyst })).toHaveAttribute("aria-current", "page")
})
