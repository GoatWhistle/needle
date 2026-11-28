import { resolve } from "node:path"
import AxeBuilder from "@axe-core/playwright"
import {
  expect,
  type Locator,
  type Page,
  type Request,
  type Response,
  test,
} from "@playwright/test"
import type { components } from "../src/shared/api/schema.gen"
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

const E2E_URL = process.env.E2E_BASE_URL
const WAV = process.env.E2E_VOICE_WAV
const QUERY = process.env.E2E_VOICE_QUERY
const SAMPLE_SECONDS = Number(process.env.E2E_VOICE_SECONDS ?? 4)
const STATUS = "/api/v1/speech/status"
const TRANSCRIPTIONS = "/api/v1/speech/transcriptions"
const SEARCH = "/api/v1/search"
const MODEL_STATUS = "/api/v1/model-status"
const INITIAL_QUERY = "Astra Linux"
const PROFILE = 7
const COPY = { en, ru }
const START_VIEWS = [
  { view: "landing", params: {}, theme: "light", locale: "en" },
  { view: "catalog", params: { view: "catalog" }, theme: "light", locale: "ru" },
  { view: "results", params: { q: INITIAL_QUERY }, theme: "dark", locale: "en" },
  { view: "landing", params: {}, theme: "dark", locale: "ru" },
] as const

type SearchResult = components["schemas"]["SearchResponse"]

async function searchMode(page: Page) {
  const response = await page.request.get(MODEL_STATUS)
  expect(response.ok()).toBe(true)
  const { mode }: components["schemas"]["ModelStatus"] = await response.json()
  test.skip(mode === "live" && process.env.E2E_VOICE_LIVE !== "1", "Live calls require an opt-in")
  return mode
}

function expectModelTrace(
  result: SearchResult,
  mode: components["schemas"]["ModelStatus"]["mode"],
) {
  expect(result.trace.model_mode).toBe(mode)
  if (mode !== "rules") {
    expect(result.trace.steps).toContainEqual(expect.objectContaining({ name: "model_read" }))
  }
}

async function loadSearch(page: Page, route: string, theme = "light", locale = "en") {
  await page.addInitScript(
    ({ theme, locale }) => {
      localStorage.setItem("app-theme", theme)
      localStorage.setItem("app-locale", locale)
    },
    { theme, locale },
  )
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

function isSearch(request: Request) {
  return new URL(request.url()).pathname === SEARCH && request.method() === "POST"
}

async function dictate(page: Page, input: Locator, mic: Locator, timer: string) {
  const initial = await input.inputValue()
  await page.keyboard.press("Space")
  await expect(mic).toHaveAttribute("aria-pressed", "true")
  await Promise.all([
    expect.poll(() => input.inputValue()).not.toBe(initial),
    expect(
      mic.getByText(timer.replace("{{seconds, number}}", String(SAMPLE_SECONDS))),
    ).toBeVisible(),
  ])
  await expect(mic).toHaveAttribute("aria-pressed", "true")
}

function observeTranscriptions(page: Page) {
  const responses: Response[] = []
  page.on("response", (response) => {
    if (new URL(response.url()).pathname === TRANSCRIPTIONS) responses.push(response)
  })
  return () => {
    const last = responses.at(-1)
    if (!last) throw new Error("Search started without a transcription response")
    return last
  }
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
    for (const { view, params, theme, locale } of START_VIEWS) {
      test(`transcribes and searches from ${view} at ${width}px ${theme} ${locale}`, async ({
        page,
      }) => {
        const mode = await searchMode(page)
        const copy = COPY[locale]
        const route = `/search?${new URLSearchParams({ ...params, profile: String(PROFILE) })}`
        await page.setViewportSize({ width, height: 900 })
        expect(await loadSearch(page, route, theme, locale)).toMatchObject({
          available: true,
          max_seconds: 15,
        })
        await expect(page.locator("html")).toHaveAttribute("data-theme", theme)
        await expect(page.locator("html")).toHaveAttribute("lang", locale)

        const header = page.getByRole("banner")
        const mic = header.getByRole("button", { name: copy.voice.label })
        const input = header.getByRole("combobox", { name: copy.label })
        await expect(mic).toHaveCount(1)
        await expect(input).toHaveCount(1)
        if (view === "results") {
          await expect(page.locator("#search-query")).toHaveText(INITIAL_QUERY)
          await expect(header.getByRole("button", { name: copy.clear })).toBeVisible()
        }

        const requests: Request[] = []
        page.on("request", (request) => {
          if (isSearch(request)) requests.push(request)
        })
        await input.focus()
        await page.keyboard.press("Tab")
        if (view === "results") await page.keyboard.press("Tab")
        await expect(mic).toBeFocused()
        expect(await mic.evaluate((button) => button.matches(":focus-visible"))).toBe(true)
        const finalTranscription = observeTranscriptions(page)
        await dictate(page, input, mic, copy.voice.timer)
        expect(requests).toHaveLength(0)
        const search = page.waitForResponse((response) => isSearch(response.request()))
        if (width === 375) await mic.click()
        else await page.keyboard.press("Enter")

        const results = await search
        const recognized = finalTranscription()
        expect(recognized.ok(), await recognized.text()).toBe(true)
        expect(recognized.request().headers()["content-type"]).toMatch(
          /^multipart\/form-data; boundary=/,
        )
        const clip: components["schemas"]["TranscribedQueryResponse"] = await recognized.json()
        expect(clip.duration_ms).toBeGreaterThanOrEqual((SAMPLE_SECONDS - 1) * 1000)
        expect(clip.text).toBe(QUERY)

        expect(results.ok(), await results.text()).toBe(true)
        const voiceResult: SearchResult = await results.json()
        const voiceFamily = firstFamily(voiceResult)
        expect(voiceFamily).toBeDefined()
        expectModelTrace(voiceResult, mode)
        const voicePayload = results.request().postDataJSON()
        expect(voicePayload).toMatchObject({
          query: clip.text,
          customer_id: PROFILE,
          use_model: true,
          literal: false,
          engine: "smart",
        })
        await expect(input).toHaveValue(clip.text)
        await expect(input).toBeFocused()
        await expect(input).toHaveAttribute("aria-expanded", "false")
        await expect(mic).toHaveCount(1)
        await expect(page.locator("#search-query")).toHaveText(clip.text)
        expect(requests).toHaveLength(1)

        const typedSearch = page.waitForResponse((response) => isSearch(response.request()))
        await header.getByRole("button", { name: copy.clear }).click()
        await input.fill(clip.text)
        await input.press("Enter")
        const typed = await typedSearch
        expect(typed.ok(), await typed.text()).toBe(true)
        expect(typed.request().postDataJSON()).toEqual(voicePayload)
        expect(firstFamily(await typed.json())).toBe(voiceFamily)
        expect(requests).toHaveLength(2)
        test.info().annotations.push({ type: "first-family-id", description: String(voiceFamily) })

        const audit = await new AxeBuilder({ page })
          .include("header")
          .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
          .analyze()
        expect(audit.violations.map((violation) => violation.id)).toEqual([])
      })
    }
  }
})

test("with voice disabled the microphone stays hidden and typed search still runs", async ({
  page,
}) => {
  test.skip(!E2E_URL || process.env.E2E_VOICE_DISABLED !== "1", "Requires the voice-disabled stand")
  await searchMode(page)
  expect(await loadSearch(page, "/search")).toEqual({
    available: false,
    model: null,
    max_seconds: 15,
  })
  const header = page.getByRole("banner")
  const input = header.getByRole("combobox", { name: en.label })
  await expect(input).toBeVisible()
  await expect(header.getByRole("button", { name: en.voice.label })).toHaveCount(0)
  const search = page.waitForResponse((response) => isSearch(response.request()))
  await input.fill(INITIAL_QUERY)
  await input.press("Enter")
  const response = await search
  expect(response.ok(), await response.text()).toBe(true)
  expect(firstFamily(await response.json())).toBeDefined()
  await expect(page.locator("#search-query")).toHaveText(INITIAL_QUERY)
})
