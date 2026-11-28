import { ApiError } from "@/shared/api"

export const SECOND_MS = 1000

const AUDIO_FORMATS = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus", "audio/mp4"]
const AUDIO_BITRATE = 64_000

interface Clip {
  readonly stop: () => void
  readonly audio: Promise<Blob>
}

export function recordClip(stream: MediaStream, maxSeconds: number, signal: AbortSignal): Clip {
  const mimeType = AUDIO_FORMATS.find((type) => MediaRecorder.isTypeSupported(type))
  const recorder = new MediaRecorder(stream, {
    audioBitsPerSecond: AUDIO_BITRATE,
    ...(mimeType ? { mimeType } : {}),
  })
  const chunks: Blob[] = []
  function stop() {
    if (recorder.state !== "inactive") recorder.stop()
  }
  const audio = new Promise<Blob>((resolve, reject) => {
    function cleanup() {
      window.clearTimeout(timer)
      signal.removeEventListener("abort", abort)
    }
    function abort() {
      cleanup()
      stop()
      reject(signal.reason)
    }

    recorder.addEventListener("dataavailable", ({ data }) => {
      if (!signal.aborted && data.size > 0) chunks.push(data)
    })
    recorder.addEventListener(
      "stop",
      () => {
        cleanup()
        const type = chunks[0]?.type || recorder.mimeType
        const clip = new Blob(chunks, { type })
        if (clip.size) resolve(clip)
        else reject(new ApiError(422, "no_speech"))
      },
      { once: true },
    )
    recorder.addEventListener(
      "error",
      () => {
        cleanup()
        reject(new ApiError(400, "microphone_unavailable"))
      },
      { once: true },
    )

    const timer = window.setTimeout(stop, maxSeconds * SECOND_MS)
    signal.addEventListener("abort", abort, { once: true })
    try {
      recorder.start()
    } catch (error) {
      cleanup()
      reject(error)
    }
  })

  return { stop, audio }
}
