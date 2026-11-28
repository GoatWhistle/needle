import { act, renderHook } from "@testing-library/react"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { useVoiceRecorder } from "@/features/voice-input/use-voice-recorder"
import { ApiError } from "@/shared/api"
import { fakeMedia, pending } from "./fake-media"

function setup() {
  const media = fakeMedia()
  const transcribe = vi
    .fn<(audio: Blob, signal: AbortSignal) => Promise<string>>()
    .mockResolvedValue("kaspersky")
  const onTranscript = vi.fn()
  const hook = renderHook(() =>
    useVoiceRecorder({ maxSeconds: 15, transcribe, onTranscript, onPreview: vi.fn() }),
  )
  return { ...hook, ...media, transcribe, onTranscript }
}

describe("voice recording", () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it("asks once and releases a late microphone stream after cancellation", async () => {
    const { result, requestPermission, stream, transcribe, stopTrack } = setup()
    const permission = pending<MediaStream>()
    requestPermission.mockReturnValue(permission.promise)

    act(() => {
      result.current.toggle()
      result.current.toggle()
    })
    expect(result.current.state.phase).toBe("asking")
    expect(requestPermission).toHaveBeenCalledTimes(1)

    act(() => result.current.cancel())
    await act(async () => permission.resolve(stream))
    expect(result.current.state.phase).toBe("idle")
    expect(stopTrack).toHaveBeenCalledOnce()
    expect(transcribe).not.toHaveBeenCalled()
  })

  it("stops at the cap and stays pending until the transcript is known", async () => {
    const { result, transcribe, onTranscript, stopTrack } = setup()
    const recognition = pending<string>()
    transcribe.mockReturnValue(recognition.promise)

    await act(async () => result.current.toggle())
    expect(result.current.state.phase).toBe("recording")

    await act(async () => vi.advanceTimersByTimeAsync(14_500))
    expect(result.current.state.phase).toBe("recording")
    await act(async () => vi.advanceTimersByTimeAsync(500))
    expect(result.current.state.phase).toBe("transcribing")
    expect(stopTrack).toHaveBeenCalledOnce()
    expect(transcribe.mock.calls[0]?.[0]).toMatchObject({ size: 5, type: "audio/webm;codecs=opus" })

    await act(async () => recognition.resolve("kaspersky"))
    expect(result.current.state).toEqual({ phase: "idle", transcript: "kaspersky" })
    expect(onTranscript).toHaveBeenCalledExactlyOnceWith("kaspersky")
  })

  it("cancels recording without uploading and can record again", async () => {
    const { result, transcribe, stopTrack } = setup()
    await act(async () => result.current.toggle())

    await act(async () => result.current.cancel())
    expect(result.current.state.phase).toBe("idle")
    expect(stopTrack).toHaveBeenCalledOnce()
    expect(transcribe).not.toHaveBeenCalled()

    await act(async () => result.current.toggle())
    await act(async () => result.current.toggle())
    expect(transcribe).toHaveBeenCalledOnce()
  })

  it("maps denied permission and keeps an API error code from recognition", async () => {
    const { result, requestPermission, transcribe } = setup()
    requestPermission.mockRejectedValueOnce(new DOMException("Denied", "NotAllowedError"))

    await act(async () => result.current.toggle())
    expect(result.current.state).toMatchObject({
      phase: "error",
      error: { code: "microphone_permission_denied" },
    })

    transcribe.mockRejectedValueOnce(new ApiError(422, "no_speech"))
    await act(async () => result.current.toggle())
    await act(async () => result.current.toggle())
    expect(result.current.state).toMatchObject({ phase: "error", error: { code: "no_speech" } })
  })

  it("aborts an in-flight upload when the hook unmounts", async () => {
    const { result, transcribe, onTranscript, unmount } = setup()
    const recognition = pending<string>()
    transcribe.mockReturnValue(recognition.promise)

    await act(async () => result.current.toggle())
    await act(async () => result.current.toggle())
    unmount()

    expect(transcribe.mock.calls[0]?.[1].aborted).toBe(true)
    await act(async () => recognition.resolve("kaspersky"))
    expect(onTranscript).not.toHaveBeenCalled()
  })
})
