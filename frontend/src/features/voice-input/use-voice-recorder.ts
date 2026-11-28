import { useCallback, useLayoutEffect, useRef, useState } from "react"
import { ApiError } from "@/shared/api"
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

export function useVoiceRecorder({ maxSeconds, transcribe, onTranscript }: RecorderOptions) {
  const [state, setState] = useState<VoiceState>({ phase: "idle" })
  const active = useRef<RecordingSession | null>(null)
  const callbacks = useRef({ transcribe, onTranscript })
  useLayoutEffect(() => {
    callbacks.current = { transcribe, onTranscript }
  }, [transcribe, onTranscript])
  useLayoutEffect(
    () => () => {
      active.current?.controller.abort()
      active.current = null
    },
    [],
  )

  async function capture(session: RecordingSession) {
    const { signal } = session.controller
    const stream = await microphone()
    try {
      signal.throwIfAborted()
      const clip = recordClip(stream, maxSeconds, signal)
      session.stop = clip.stop
      setState({ phase: "recording", stream, startedAt: performance.now() })
      return await clip.audio
    } finally {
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
      callbacks.current.onTranscript(transcript)
    } catch (error) {
      if (!signal.aborted) setState({ phase: "error", error })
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
    setState({ phase: "idle", cancelled: true })
  }, [])

  return { state, toggle, cancel }
}
