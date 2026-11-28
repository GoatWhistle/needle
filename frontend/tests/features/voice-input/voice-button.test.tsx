import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { act, fireEvent, render, screen } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { afterEach, expect, it, vi } from "vitest"
import { VoiceButton } from "@/features/voice-input"
import { speechStatus, transcribeSpeech } from "@/features/voice-input/voice-input.queries"
import { ApiError } from "@/shared/api"
import { i18n } from "@/shared/i18n"
import { fakeMedia, pending } from "./fake-media"

vi.mock("@/features/voice-input/voice-input.queries", () => ({
  speechStatus: vi.fn(),
  transcribeSpeech: vi.fn(),
}))

const available = { available: true, model: "v4_ctc", max_seconds: 15 }
const status = vi.mocked(speechStatus)
const transcribe = vi.mocked(transcribeSpeech)

function setup() {
  const search = vi.fn()
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const view = render(
    <QueryClientProvider client={client}>
      <VoiceButton onTranscript={search} onPreview={vi.fn()} />
    </QueryClientProvider>,
  )
  return { ...view, search }
}

async function voiceButton() {
  return screen.findByRole("button", { name: i18n.t("search:voice.label") })
}

afterEach(() => {
  vi.resetAllMocks()
  vi.unstubAllGlobals()
})

it("hides without a secure recorder and does not check the API", () => {
  fakeMedia()
  vi.stubGlobal("isSecureContext", false)
  setup()
  expect(screen.queryByRole("button")).toBeNull()
  expect(status).not.toHaveBeenCalled()
})

it("hides when the speech service is unavailable", async () => {
  fakeMedia()
  status.mockResolvedValue({ ...available, available: false, model: null })

  await act(async () => {
    setup()
  })
  expect(status).toHaveBeenCalledOnce()
  expect(screen.queryByRole("button")).toBeNull()
})

it("announces asking, recording, recognizing, and success from the keyboard", async () => {
  const { requestPermission, stream } = fakeMedia()
  const permission = pending<MediaStream>()
  requestPermission.mockReturnValue(permission.promise)
  status.mockResolvedValue(available)
  const recognition = pending<string>()
  transcribe.mockReturnValue(recognition.promise)
  const { search } = setup()
  const user = userEvent.setup()

  const button = await voiceButton()
  button.focus()
  await user.keyboard("[Space]")
  expect(button.getAttribute("aria-busy")).toBe("true")
  expect(screen.getByRole("status").textContent).toBe(i18n.t("search:voice.asking"))

  await act(async () => permission.resolve(stream))
  expect(button.getAttribute("aria-pressed")).toBe("true")
  expect(screen.getByRole("status").textContent).toBe(i18n.t("search:voice.started"))

  await user.keyboard("[Enter]")
  expect(button.getAttribute("aria-pressed")).toBe("false")
  expect(button.getAttribute("aria-busy")).toBe("true")
  expect(screen.getByRole("status").textContent).toBe(i18n.t("search:voice.transcribing"))

  await act(async () => recognition.resolve("kaspersky"))
  expect(search).toHaveBeenCalledExactlyOnceWith("kaspersky")
  expect(screen.getByRole("status").textContent).toBe(
    i18n.t("search:voice.recognized", { query: "kaspersky" }),
  )
})

it("Escape releases the microphone without uploading", async () => {
  const { stopTrack } = fakeMedia()
  status.mockResolvedValue(available)
  const { search } = setup()
  const button = await voiceButton()

  await act(async () => fireEvent.click(button))
  expect(button.getAttribute("aria-pressed")).toBe("true")

  await act(async () => fireEvent.keyDown(document, { key: "Escape" }))
  expect(button.getAttribute("aria-pressed")).toBe("false")
  expect(screen.getByRole("status").textContent).toBe(i18n.t("search:voice.cancelled"))
  expect(stopTrack).toHaveBeenCalledOnce()
  expect(transcribe).not.toHaveBeenCalled()
  expect(search).not.toHaveBeenCalled()
})

it("shows localized permission and recognition errors and allows another recording", async () => {
  const { requestPermission } = fakeMedia()
  requestPermission.mockRejectedValueOnce(new DOMException("Denied", "NotAllowedError"))
  transcribe.mockRejectedValue(new ApiError(422, "no_speech"))
  status.mockResolvedValue(available)
  setup()
  const button = await voiceButton()

  await act(async () => fireEvent.click(button))
  const permission = i18n.t("errors:api.microphone_permission_denied")
  expect(screen.getByRole("status").textContent).toBe(permission)
  expect(screen.getAllByText(permission)).toHaveLength(2)

  await act(async () => fireEvent.click(button))
  await act(async () => fireEvent.click(button))
  expect(screen.getByRole("status").textContent).toBe(i18n.t("errors:api.no_speech"))
})
