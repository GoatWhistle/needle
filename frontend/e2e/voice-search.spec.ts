import { resolve } from "node:path"
import AxeBuilder from "@axe-core/playwright"
import { expect, type Page, test } from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import copy from "../src/shared/i18n/locales/en/search.json" with { type: "json" }

const E2E_URL = process.env.E2E_BASE_URL
const WAV = process.env.E2E_VOICE_WAV
const QUERY = process.env.E2E_VOICE_QUERY
const SAMPLE_SECONDS = Number(process.env.E2E_VOICE_SECONDS ?? 4)
const STATUS = "/api/v1/speech/status"
const TRANSCRIPTIONS = "/api/v1/speech/transcriptions"
const SEARCH = "/api/v1/search"
const INITIAL_QUERY = "Astra Linux"
const START_VIEWS = [
  { view: "landing", route: "/search" },
  { view: "catalog", route: "/search?view=catalog" },
  { view: "results", route: `/search?${new URLSearchParams({ q: INITIAL_QUERY })}` },
]

type SearchResult = components["schemas"]["SearchResponse"]

async function loadSearch(page: Page, route: string) {
  await page.addInitScript(() => {
    localStorage.setItem("app-locale", "en")
    localStorage.setItem("needle.use-model", "false")
  })
  const status = page.waitForResponse((response) => new URL(response.url()).pathname === STATUS)
  await page.goto(route)
  const response = await status
  expect(response.ok()).toBe(true)
  const body: components["schemas"]["SpeechStatusResponse"] = await response.json()
  return body
}

function firstFamily(response: SearchResult) {
  return response.groups.flatMap((group) => group.products)[0]?.family_id
}

test.use({
  permissions: ["microphone"],
  launchOptions: {
    args: WAV
      ? [
          "--use-fake-device-for-media-stream",
          "--use-fake-ui-for-media-stream",
          `--use-file-for-fake-audio-capture=${resolve(WAV)}%noloop`,
        ]
      : [],
  },
})

test.describe("voice-enabled search", () => {
  test.skip(
    !E2E_URL || !WAV || !QUERY,
    "Requires the voice stand, a WAV file, and its reference text",
  )

  for (const width of [375, 1440]) {
    for (const { view, route } of START_VIEWS) {
      test(`transcribes and searches from ${view} at ${width}px`, async ({ page }) => {
        await page.setViewportSize({ width, height: 900 })
        expect(await loadSearch(page, route)).toMatchObject({ available: true, max_seconds: 15 })

        const header = page.getByRole("banner")
        const mic = header.getByRole("button", { name: copy.voice.label })
        const input = header.getByRole("combobox", { name: copy.label })
        await expect(mic).toHaveCount(1)
        await expect(input).toHaveCount(1)
        if (view === "results")
          await expect(page.locator("#search-query")).toHaveText(INITIAL_QUERY)

        const baseline = await page.request.post("/api/v1/evaluation/search", {
          data: { query: QUERY, use_model: false },
        })
        expect(baseline.ok()).toBe(true)
        const typed: SearchResult = await baseline.json()
        expect(firstFamily(typed)).toBeDefined()

        await mic.focus()
        await page.keyboard.press("Space")
        await expect(mic).toHaveAttribute("aria-pressed", "true")
        await expect(
          mic.getByText(copy.voice.timer.replace("{{seconds, number}}", String(SAMPLE_SECONDS))),
        ).toBeVisible()
        const transcription = page.waitForResponse(
          (response) => new URL(response.url()).pathname === TRANSCRIPTIONS,
        )
        const search = page.waitForResponse(
          (response) =>
            new URL(response.url()).pathname === SEARCH && response.request().method() === "POST",
        )
        await page.keyboard.press("Enter")

        const recognized = await transcription
        expect(recognized.ok(), await recognized.text()).toBe(true)
        expect(recognized.request().headers()["content-type"]).toMatch(
          /^multipart\/form-data; boundary=/,
        )
        const clip: components["schemas"]["TranscribedQueryResponse"] = await recognized.json()
        expect(clip.text).toBe(QUERY)

        const results = await search
        expect(results.ok(), await results.text()).toBe(true)
        expect(results.request().postDataJSON()).toMatchObject({ query: clip.text })
        expect(firstFamily(await results.json())).toBe(firstFamily(typed))
        await expect(input).toHaveValue(clip.text)
        await expect(input).toBeFocused()
        await expect(input).toHaveAttribute("aria-expanded", "false")
        await expect(mic).toHaveCount(1)

        const audit = await new AxeBuilder({ page })
          .include("header")
          .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
          .analyze()
        expect(audit.violations.map((violation) => violation.id)).toEqual([])
      })
    }
  }
})

test("the disabled voice endpoint returns HTTP 200 and the header has no microphone", async ({
  page,
}) => {
  test.skip(!E2E_URL || process.env.E2E_VOICE_DISABLED !== "1", "Requires the voice-disabled stand")
  expect(await loadSearch(page, "/search")).toEqual({
    available: false,
    model: null,
    max_seconds: 15,
  })
  const header = page.getByRole("banner")
  await expect(header.getByRole("combobox", { name: copy.label })).toBeVisible()
  await expect(header.getByRole("button", { name: copy.voice.label })).toHaveCount(0)
})
