import { api, unwrap } from "@/shared/api"

export function speechStatus(signal: AbortSignal) {
  return unwrap(api.GET("/api/v1/speech/status", { signal }))
}

export async function transcribeSpeech(audio: Blob, signal: AbortSignal): Promise<string> {
  const format = audio.type.split(";")[0]?.split("/")[1]
  const filename = `voice.${format ?? "webm"}`
  const transcript = await unwrap(
    api.POST("/api/v1/speech/transcriptions", {
      body: { audio: filename },
      signal,
      bodySerializer(body) {
        const form = new FormData()
        form.append("audio", audio, body.audio)
        return form
      },
    }),
  )
  return transcript.text
}
