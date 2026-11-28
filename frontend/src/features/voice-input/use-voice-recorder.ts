import { useCallback, useLayoutEffect, useRef, useState } from "react"
import { ApiError } from "@/shared/api"
import { previewAudio } from "./preview-audio"
import { recordClip } from "./record-clip"

export type VoiceState =
  | { readonly phase: "idle"; readonly transcript?: string; readonly cancelled?: boolean }
  | { readonly phase: "asking" }
  | { readonly phase: "recording"; readonly stream: MediaStream; readonly startedAt: number }
  | { readonly phase: "transcribing" }
  | { readonly phase: "error"; readonly error: unknown }

interface RecorderOptions {
  readonly maxSeconds: number
  readonly transcribe: (audio: Blob, signal: AbortSignal) => Promise<string>
  readonly onTranscript: (transcript: string) => void
  readonly onPreview: (transcript: string | null) => void
}

interface RecordingSession {
  readonly controller: AbortController
  stop?: () => void
}

export function supportsVoiceRecording(): boolean {
  return (
    globalThis.isSecureContext &&
    typeof globalThis.MediaRecorder === "function" &&
    typeof navigator.mediaDevices?.getUserMedia === "function"
  )
}

async function microphone(): Promise<MediaStream> {
  try {
    return await navigator.mediaDevices.getUserMedia({ audio: true })
  } catch (error) {
    if (error instanceof DOMException && error.name === "NotAllowedError") {
      throw new ApiError(403, "microphone_permission_denied")
    }
    throw new ApiError(400, "microphone_unavailable")
  }
}

export function useVoiceRecorder({
  maxSeconds,
  transcribe,
  onTranscript,
  onPreview,
}: RecorderOptions) {
  const [state, setState] = useState<VoiceState>({ phase: "idle" })
  const active = useRef<RecordingSession | null>(null)
  const callbacks = useRef({ transcribe, onTranscript, onPreview })
  useLayoutEffect(() => {
    callbacks.current = { transcribe, onTranscript, onPreview }
  }, [transcribe, onTranscript, onPreview])
  useLayoutEffect(
    () => () => {
      if (!active.current) return
      active.current.controller.abort()
      active.current = null
      callbacks.current.onPreview(null)
    },
    [],
  )

  async function capture(session: RecordingSession) {
    const { signal } = session.controller
    const stream = await microphone()
    const preview = new AbortController()
    try {
      signal.throwIfAborted()
      const clip = recordClip(stream, maxSeconds, signal)
      session.stop = () => {
        preview.abort()
        clip.stop()
      }
      void previewAudio(stream, preview.signal, async (audio) => {
        const text = (await callbacks.current.transcribe(audio, preview.signal)).trim()
        if (text && !signal.aborted && !preview.signal.aborted) callbacks.current.onPreview(text)
      }).catch(() => undefined)
      setState({ phase: "recording", stream, startedAt: performance.now() })
      return await clip.audio
    } finally {
      preview.abort()
      for (const track of stream.getTracks()) track.stop()
    }
  }

  async function start(session: RecordingSession) {
    const { signal } = session.controller
    try {
      setState({ phase: "asking" })
      const clip = await capture(session)
      signal.throwIfAborted()
      delete session.stop
      setState({ phase: "transcribing" })
      const transcript = (await callbacks.current.transcribe(clip, signal)).trim()
      signal.throwIfAborted()
      if (!transcript) throw new ApiError(422, "no_speech")
      active.current = null
      setState({ phase: "idle", transcript })
      callbacks.current.onPreview(null)
      callbacks.current.onTranscript(transcript)
    } catch (error) {
      if (!signal.aborted) {
        callbacks.current.onPreview(null)
        setState({ phase: "error", error })
      }
    } finally {
      if (active.current === session) active.current = null
    }
  }

  function toggle() {
    if (active.current) {
      active.current.stop?.()
      return
    }
    const session = { controller: new AbortController() }
    active.current = session
    void start(session)
  }

  const cancel = useCallback(() => {
    const session = active.current
    if (!session) return
    active.current = null
    session.controller.abort()
    callbacks.current.onPreview(null)
    setState({ phase: "idle", cancelled: true })
  }, [])

  return { state, toggle, cancel }
}
