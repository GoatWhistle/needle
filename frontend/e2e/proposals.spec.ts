import { expect, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import ru from "../src/shared/i18n/locales/ru/staff.json" with { type: "json" }

type Proposal = components["schemas"]["ProposalResponse"]
type Search = components["schemas"]["SearchResponse"]

test.skip(process.env.E2E_TEAM_WORKSPACE !== "1", "Exercises the local team workspace")

test("review applies a proven synonym immediately to the same search", async ({
  page,
  request,
}) => {
  const query = process.env.E2E_REVIEW_QUERY ?? ""
  test.skip(!query || !process.env.E2E_BASE_URL, "Requires a pending proposal on a demo database")
  test.setTimeout(240_000)
  const live = process.env.E2E_REVIEW_MODE === "live"
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "ru")
  })
  await page.goto("/staff")
  await page.getByRole("combobox", { name: ru.filters.source }).click()
  await page.getByRole("option", { name: ru.filters.synthetic }).click()
  await page.getByRole("link", { name: ru.analyst, exact: true }).click()
  const analyzed = page.waitForResponse((r) => r.url().endsWith("/api/v1/analysis"), {
    timeout: 210_000,
  })
  await page.getByRole("button", { name: ru.proposals.analyze }).click()
  const response = await analyzed
  expect(response.ok()).toBeTruthy()
  expect(response.request().postDataJSON().use_model).toBe(true)
  const analysis: components["schemas"]["AnalysisResponse"] = await response.json()
  const step = analysis.steps?.find((item) => item.query === query)
  expect(step?.verified).toBe(true)
  if (live) expect(["live", "cached"]).toContain(step?.mode)
  else expect(step?.mode).toBe("rules")
  const queue = await request.get("/api/v1/proposals?synthetic=true")
  expect(queue.ok()).toBeTruthy()
  const proposals: Proposal[] = await queue.json()
  const proposal = proposals.find((item) => item.synonym_text === query)
  if (!proposal) throw new Error(`Expected a pending proposal for ${query}`)
  const before = await request.post("/api/v1/evaluation/search", {
    data: { query, use_model: false },
  })
  const initial: Search = await before.json()
  expect(initial.groups.flatMap((g) => g.products).map((p) => p.family_id)).not.toContain(
    proposal.family_id,
  )
  const card = page.getByRole("article").filter({ has: page.getByRole("heading", { name: query }) })
  await expect(card).toContainText(ru.proposals.first)
  const decision = page.waitForResponse((r) => r.url().endsWith(`/proposals/${proposal.id}/review`))
  await card.getByRole("button", { name: ru.proposals.accept }).click()
  expect((await decision).ok()).toBeTruthy()
  const link = page.getByRole("link").filter({ hasText: query }).filter({ hasText: /«/ })
  await link.click()
  await expect(page).toHaveURL(/search\?q=/)
  const first = page.getByRole("main").getByRole("article").first()
  await expect(first).toContainText(proposal.evidence.target_name ?? "")
  const repeat = await request.post(`/api/v1/proposals/${proposal.id}/review`, {
    data: { decision: "accept" },
  })
  expect(repeat.ok()).toBeTruthy()
  expect((await repeat.json()).status).toBe("accepted")
})
