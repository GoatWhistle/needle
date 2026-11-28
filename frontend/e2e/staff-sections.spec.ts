import { expect, test } from "@playwright/test"
import ru from "../src/shared/i18n/locales/ru/staff.json" with { type: "json" }

test.skip(process.env.E2E_TEAM_WORKSPACE !== "1", "Exercises the local team workspace")

test("staff links open the analyst and published runs and support browser history", async ({
  page,
}) => {
  test.skip(!process.env.E2E_BASE_URL, "Requires reports and the proposal queue")
  await page.addInitScript(() => localStorage.setItem("app-locale", "ru"))
  await page.goto("/staff")
  const nav = page.getByRole("navigation", { name: ru.sections })
  await page.getByRole("combobox", { name: ru.filters.period }).click()
  await page.getByRole("option").nth(1).click()
  const period = await page.getByRole("combobox", { name: ru.filters.period }).innerText()
  await nav.getByRole("link", { name: ru.analyst }).click()
  await expect(page).toHaveURL(/#staff-analyst$/)
  await expect(page.getByRole("button", { name: ru.proposals.analyze })).toBeEnabled()
  await expect(page.getByRole("combobox", { name: ru.filters.period })).toHaveText(period)
  await nav.getByRole("link", { name: ru.runsNav }).click()
  await expect(page.getByRole("columnheader", { name: /BM25/ })).toBeVisible()
  await page.getByRole("combobox", { name: ru.evaluation.runPicker }).click()
  await page.getByRole("option").last().click()
  await page.goBack()
  await expect(page.getByRole("heading", { name: ru.proposals.title })).toBeVisible()
  await page.reload()
  await expect(nav.getByRole("link", { name: ru.analyst })).toHaveAttribute("aria-current", "page")
})
