import { join } from "node:path"
import AxeBuilder from "@axe-core/playwright"
import { expect, type Page, test } from "@playwright/test"
import enErrors from "../src/shared/i18n/locales/en/errors.json" with { type: "json" }
import en from "../src/shared/i18n/locales/en/search.json" with { type: "json" }
import ruErrors from "../src/shared/i18n/locales/ru/errors.json" with { type: "json" }
import ru from "../src/shared/i18n/locales/ru/search.json" with { type: "json" }

const SHOTS = process.env.E2E_VOICE_SHOTS_DIR
const VOICE_STATUS = "**/api/v1/speech/status"
const TRANSCRIPTIONS = "**/api/v1/speech/transcriptions"
const WCAG = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]
const COPY = {
  en: { search: en, errors: enErrors },
  ru: { search: ru, errors: ruErrors },
}

async function auditHeader(page: Page) {
  const result = await new AxeBuilder({ page }).include("header").withTags(WCAG).analyze()
  expect(result.violations.map((item) => item.id)).toEqual([])
}

test.use({
  permissions: ["microphone"],
  launchOptions: { args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"] },
})

test.describe("voice UI state matrix with test-only inputs", () => {
  test.skip(
    !SHOTS || !process.env.E2E_BASE_URL,
    "Requires the stand and a screenshot output directory",
  )

  for (const width of [375, 1440]) {
    for (const theme of ["light", "dark"] as const) {
      for (const locale of ["ru", "en"] as const) {
        test(`voice states ${width}px ${theme} ${locale}`, async ({ page }) => {
          if (!SHOTS) throw new Error("Provide E2E_VOICE_SHOTS_DIR")
          const copies = COPY[locale]
          await page.setViewportSize({ width, height: 900 })
          await page.addInitScript(
            ([chosenTheme, chosenLocale]) => {
              localStorage.setItem("app-theme", chosenTheme ?? "light")
              localStorage.setItem("app-locale", chosenLocale ?? "ru")
              const requestMicrophone = navigator.mediaDevices.getUserMedia.bind(
                navigator.mediaDevices,
              )
              navigator.mediaDevices.getUserMedia = (constraints) =>
                sessionStorage.getItem("voice-test-permission") === "waiting"
                  ? new Promise<MediaStream>(() => {})
                  : requestMicrophone(constraints)
            },
            [theme, locale],
          )

          let available = false
          await page.route(VOICE_STATUS, (route) =>
            route.fulfill({
              json: { available, model: available ? "v4_ctc" : null, max_seconds: 15 },
            }),
          )

          let releaseRecognition: () => void = () => {}
          const recognition = new Promise<void>((resolve) => {
            releaseRecognition = resolve
          })
          await page.route(TRANSCRIPTIONS, async (route) => {
            await recognition
            await route.fulfill({ status: 422, json: { code: "no_speech", message: "No speech" } })
          })

          const header = page.getByRole("banner")
          const mic = header.getByRole("button", { name: copies.search.voice.label })
          const input = header.getByRole("combobox", { name: copies.search.label })
          const stateBadge = header.locator("[data-voice-state]")
          const shot = async (state: string) => {
            await expect(page.locator("html")).toHaveAttribute("data-theme", theme)
            await expect(page.locator("html")).toHaveAttribute("lang", locale)
            expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width)
            if (state !== "hidden")
              await expect(stateBadge).toHaveAttribute("data-voice-state", state)
            await page.screenshot({
              path: join(SHOTS, `${width}-${theme}-${locale}-${state}.png`),
              animations: "disabled",
            })
          }

          try {
            const status = page.waitForResponse(VOICE_STATUS)
            await page.goto("/search")
            expect((await status).ok()).toBe(true)
            await expect(input).toBeVisible()
            await expect(mic).toHaveCount(0)
            await shot("hidden")

            available = true
            await page.reload()
            await expect(mic).toBeVisible()
            const bounds = await mic.boundingBox()
            expect(bounds?.width).toBeGreaterThanOrEqual(44)
            expect(bounds?.height).toBeGreaterThanOrEqual(44)
            await shot("idle")

            await page.evaluate(() => sessionStorage.setItem("voice-test-permission", "waiting"))
            await mic.click()
            await expect(mic).toHaveAttribute("aria-busy", "true")
            await shot("asking")

            await page.keyboard.press("Escape")
            await expect(mic).not.toHaveAttribute("aria-busy", "true")
            await page.evaluate(() => sessionStorage.removeItem("voice-test-permission"))
            await mic.click()
            await expect(mic).toHaveAttribute("aria-pressed", "true")
            await expect(
              mic.getByText(copies.search.voice.timer.replace("{{seconds, number}}", "1")),
            ).toBeVisible()
            await shot("recording")
            await auditHeader(page)

            await mic.click()
            await expect(mic).toHaveAttribute("aria-busy", "true")
            await shot("transcribing")

            releaseRecognition()
            const message = stateBadge.getByText(copies.errors.api.no_speech).first()
            await expect(message).toBeInViewport()
            const messageBounds = await message.boundingBox()
            expect(messageBounds?.x).toBeGreaterThanOrEqual(0)
            expect((messageBounds?.x ?? 0) + (messageBounds?.width ?? 0)).toBeLessThanOrEqual(width)
            await shot("error")
            await auditHeader(page)
          } finally {
            releaseRecognition()
            await page.unrouteAll({ behavior: "ignoreErrors" })
          }
        })
      }
    }
  }
})
