import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { act, render, screen, waitFor } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { useState } from "react"
import { createMemoryRouter, Outlet, RouterProvider } from "react-router"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { modelStatus, search, suggest } from "@/entities/catalog"
import { previewAudio } from "@/features/voice-input/preview-audio"
import { speechStatus, transcribeSpeech } from "@/features/voice-input/voice-input.queries"
import { SearchPage } from "@/pages/search/search-page"
import { ApiError } from "@/shared/api"
import { createI18n, LocaleProvider } from "@/shared/i18n"
import errors from "@/shared/i18n/locales/en/errors.json"
import copy from "@/shared/i18n/locales/en/search.json"
import { fakeMedia, pending } from "../../features/voice-input/fake-media"

vi.mock("@/entities/catalog", () => ({
  modelStatus: vi.fn(),
  search: vi.fn(),
  suggest: vi.fn(),
}))
vi.mock("@/features/voice-input/preview-audio", () => ({ previewAudio: vi.fn() }))
vi.mock("@/features/voice-input/voice-input.queries", () => ({
  speechStatus: vi.fn(),
  transcribeSpeech: vi.fn(),
}))
vi.mock("@/pages/search/search-start", () => ({
  SearchStart: ({ fieldRef }: { fieldRef: (slot: HTMLDivElement | null) => void }) => (
    <div ref={fieldRef} />
  ),
}))

const recognize = vi.mocked(transcribeSpeech)
const findProducts = vi.mocked(search)
const query = "kaspersky for business"
const draft = "Astra"

function Layout() {
  const [host, setHost] = useState<HTMLDivElement | null>(null)
  return (
    <>
      <header>
        <div ref={setHost} />
      </header>
      <Outlet context={host} />
    </>
  )
}

async function setup() {
  const router = createMemoryRouter(
    [
      { Component: Layout, children: [{ path: "/search", Component: SearchPage }] },
      { path: "/other", element: null },
    ],
    { initialEntries: ["/search?profile=7"] },
  )
  render(
    <QueryClientProvider client={new QueryClient()}>
      <LocaleProvider instance={createI18n("en")}>
        <RouterProvider router={router} />
      </LocaleProvider>
    </QueryClientProvider>,
  )
  const mic = await screen.findByRole("button", { name: copy.voice.label })
  const input = screen.getByRole<HTMLInputElement>("combobox", { name: copy.label })
  return { router, mic, input, user: userEvent.setup() }
}

async function stopRecording({ mic, user }: Awaited<ReturnType<typeof setup>>) {
  await user.click(mic)
  expect(mic.getAttribute("aria-pressed")).toBe("true")
  await user.click(mic)
  expect(recognize).toHaveBeenCalledOnce()
  expect(findProducts).not.toHaveBeenCalled()
}

beforeEach(() => {
  fakeMedia()
  vi.mocked(previewAudio).mockResolvedValue(undefined)
  vi.mocked(modelStatus).mockResolvedValue({ mode: "live" })
  vi.mocked(speechStatus).mockResolvedValue({ available: true, model: "v4_ctc", max_seconds: 15 })
  vi.mocked(suggest).mockResolvedValue([])
  findProducts.mockReturnValue(pending<Awaited<ReturnType<typeof search>>>().promise)
  document.documentElement.style.setProperty("--delay-debounce", "1ms")
})

it("shows provisional words without searching and submits the full recording once on stop", async () => {
  const { mic, input, user } = await setup()
  await user.click(mic)
  const preview = vi.mocked(previewAudio).mock.calls[0]
  if (!preview) throw new Error("Expected a recording")
  recognize.mockResolvedValueOnce("kaspersky")
  await act(() => preview[2](new Blob(["prefix"])))
  expect(input.value).toBe("kaspersky")
  expect(findProducts).not.toHaveBeenCalled()
  const late = pending<string>()
  const final = pending<string>()
  recognize.mockReturnValueOnce(late.promise).mockReturnValueOnce(final.promise)
  const delayedPreview = preview[2](new Blob(["more audio"]))
  await user.click(mic)
  expect(preview[1].aborted).toBe(true)
  await act(async () => final.resolve(query))
  await act(async () => {
    late.resolve("older words")
    await delayedPreview
  })
  expect(input.value).toBe(query)
  expect(findProducts).toHaveBeenCalledExactlyOnceWith(query, 7, false)
})

it("restores the typed draft when dictation is cancelled after a preview", async () => {
  const { input, mic, user } = await setup()
  await user.type(input, draft)
  await user.click(mic)
  const preview = vi.mocked(previewAudio).mock.calls[0]
  if (!preview) throw new Error("Expected a recording")
  recognize.mockResolvedValueOnce("spoken words")
  await act(() => preview[2](new Blob(["prefix"])))
  expect(input.value).toBe("spoken words")
  await user.keyboard("{Escape}")
  expect(input.value).toBe(draft)
  expect(preview[1].aborted).toBe(true)
  expect(findProducts).not.toHaveBeenCalled()
})

afterEach(() => {
  document.documentElement.style.removeProperty("--delay-debounce")
  vi.resetAllMocks()
  vi.unstubAllGlobals()
})

it("searches once for the transcript with the current profile and mode, then accepts edits", async () => {
  vi.mocked(suggest).mockResolvedValue([
    {
      family_id: 7,
      name: "Astra Linux",
      vendor: "Astra",
      vendor_slug: "astra",
      category_id: 1,
      category: "Operating system",
      product_type: "software",
      position_id: 7,
      position_name: "Astra Linux licence",
      attributes: {},
      constraint_checks: [],
      price_kopecks: 0,
      renewal_only: false,
      old_price_kopecks: 0,
      available: true,
      url: "https://example.test/astra",
      picture_url: null,
      variant_count: 1,
      verdict: "exact",
    },
  ])
  const recognition = pending<string>()
  recognize.mockReturnValue(recognition.promise)
  const view = await setup()
  const { input, mic, router, user } = view

  await user.type(input, draft)
  await screen.findByRole("option", { name: /Astra Linux/ })
  await user.keyboard("{ArrowDown}")
  expect(input.getAttribute("aria-activedescendant")).toBeTruthy()
  expect(mic.getAttribute("type")).toBe("button")

  await stopRecording(view)
  await act(async () => recognition.resolve(` ${query} `))
  await waitFor(() => expect(findProducts).toHaveBeenCalledExactlyOnceWith(query, 7, false))
  expect(new URLSearchParams(router.state.location.search).get("q")).toBe(query)
  expect(input.value).toBe(query)
  expect(document.activeElement).toBe(input)
  expect(input.getAttribute("aria-expanded")).toBe("false")
  expect(input.getAttribute("aria-activedescendant")).toBeNull()

  await user.type(input, " 20{Enter}")
  await waitFor(() => expect(findProducts).toHaveBeenCalledTimes(2))
  expect(findProducts).toHaveBeenLastCalledWith(`${query} 20`, 7, false)
})

it("cancels on Escape while recording without changing the field or searching", async () => {
  const { input, mic, user } = await setup()
  await user.type(input, draft)
  await user.click(mic)
  await user.keyboard("{Escape}")
  expect(mic.getAttribute("aria-pressed")).toBe("false")
  expect(input.value).toBe(draft)
  expect(recognize).not.toHaveBeenCalled()
  expect(findProducts).not.toHaveBeenCalled()
})

it.each(["Escape", "manual edit", "route exit"])(
  "discards a late transcript after %s",
  async (interruption) => {
    const recognition = pending<string>()
    recognize.mockReturnValue(recognition.promise)
    const view = await setup()
    const { input, router, user } = view
    await user.type(input, draft)
    await stopRecording(view)

    if (interruption === "Escape") await user.keyboard("{Escape}")
    if (interruption === "manual edit") await user.type(input, " Office")
    if (interruption === "route exit") await act(() => router.navigate("/other"))
    expect(recognize.mock.calls[0]?.[1].aborted).toBe(true)
    await act(async () => recognition.resolve(query))

    if (interruption !== "route exit") {
      expect(input.value).toBe(interruption === "manual edit" ? `${draft} Office` : draft)
    }
    expect(findProducts).not.toHaveBeenCalled()
  },
)

it.each([
  [422, "no_speech"],
  [503, "speech_unavailable"],
] as const)(
  "keeps the field and shows the reason after a speech error %s",
  async (status, code) => {
    recognize.mockRejectedValue(new ApiError(status, code))
    const view = await setup()
    await view.user.type(view.input, draft)
    await stopRecording(view)
    expect(await screen.findAllByText(errors.api[code])).toHaveLength(2)
    expect(view.input.value).toBe(draft)
    expect(findProducts).not.toHaveBeenCalled()
  },
)
