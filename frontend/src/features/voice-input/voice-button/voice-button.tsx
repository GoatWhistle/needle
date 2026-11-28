import { useMutation, useQuery } from "@tanstack/react-query"
import { type Ref, useEffect, useId, useImperativeHandle } from "react"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Banner, Button, Icon } from "@/shared/ui"
import { supportsVoiceRecording, useVoiceRecorder, type VoiceState } from "../use-voice-recorder"
import { speechStatus, transcribeSpeech } from "../voice-input.queries"
import { RecordingIndicator } from "./recording-indicator"
import styles from "./voice-button.module.css"

export interface VoiceButtonHandle {
  readonly cancel: () => void
}

interface VoiceButtonProps {
  readonly ref?: Ref<VoiceButtonHandle> | undefined
  readonly onTranscript: (query: string) => void
  readonly onPreview: (query: string | null) => void
}

const SPEECH_HEALTH_INTERVAL = 10_000

export function VoiceButton({ ref, onTranscript, onPreview }: VoiceButtonProps) {
  const supported = supportsVoiceRecording()
  const status = useQuery({
    queryKey: ["speech-status"],
    queryFn: ({ signal }) => speechStatus(signal),
    enabled: supported,
    retry: false,
    staleTime: SPEECH_HEALTH_INTERVAL,
    refetchInterval: SPEECH_HEALTH_INTERVAL,
  })
  if (!supported || status.isError || !status.data?.available) return null
  return (
    <VoiceControl
      ref={ref}
      onTranscript={onTranscript}
      onPreview={onPreview}
      maxSeconds={status.data.max_seconds}
    />
  )
}

function useVoiceFeedback(state: VoiceState) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  switch (state.phase) {
    case "asking":
      return {
        announcement: t("search:voice.asking"),
        tooltip: t("search:voice.asking"),
        show: true,
      }
    case "recording":
      return {
        announcement: t("search:voice.started"),
        tooltip: t("search:voice.stop"),
        show: false,
      }
    case "transcribing":
      return {
        announcement: t("search:voice.transcribing"),
        tooltip: t("search:voice.transcribing"),
        show: true,
      }
    case "error":
      return {
        announcement: errorText(state.error),
        tooltip: t("search:voice.retry"),
        show: true,
      }
    case "idle":
      return {
        announcement: idleAnnouncement(state, t),
        tooltip: t("search:voice.label"),
        show: false,
      }
  }
}

function idleAnnouncement(
  state: Extract<VoiceState, { phase: "idle" }>,
  t: ReturnType<typeof useTranslation>["t"],
) {
  if (state.transcript) return t("search:voice.recognized", { query: state.transcript })
  if (state.cancelled) return t("search:voice.cancelled")
  return ""
}

function VoiceControl({
  maxSeconds,
  onTranscript,
  onPreview,
  ref,
}: VoiceButtonProps & { readonly maxSeconds: number }) {
  const { t } = useTranslation()
  const description = useId()
  const recognizer = useMutation({
    mutationFn: ({ audio, signal }: { audio: Blob; signal: AbortSignal }) =>
      transcribeSpeech(audio, signal),
    retry: false,
    gcTime: 0,
  })
  const { state, toggle, cancel } = useVoiceRecorder({
    maxSeconds,
    onTranscript,
    onPreview,
    transcribe: async (audio, signal) => {
      try {
        return await recognizer.mutateAsync({ audio, signal })
      } finally {
        recognizer.reset()
      }
    },
  })
  const recording = state.phase === "recording"
  const pending = state.phase === "asking" || state.phase === "transcribing"
  const feedback = useVoiceFeedback(state)
  useImperativeHandle(ref, () => ({ cancel }), [cancel])
  useEffect(() => {
    if (!recording && !pending) return
    function cancelOnEscape(event: KeyboardEvent) {
      if (event.key !== "Escape") return
      event.preventDefault()
      cancel()
    }
    document.addEventListener("keydown", cancelOnEscape)
    return () => document.removeEventListener("keydown", cancelOnEscape)
  }, [cancel, pending, recording])

  return (
    <div className={styles.control} data-voice-state={state.phase}>
      <Button
        className={styles.button}
        type="button"
        variant="ghost"
        aria-label={t("search:voice.label")}
        aria-pressed={recording}
        title={feedback.tooltip}
        aria-describedby={feedback.show ? description : undefined}
        pending={pending}
        onClick={toggle}
      >
        {recording ? (
          <RecordingIndicator
            stream={state.stream}
            startedAt={state.startedAt}
            maxSeconds={maxSeconds}
          />
        ) : (
          <Icon name="microphone" size="sm" />
        )}
      </Button>
      {feedback.show && (
        <div id={description} className={styles.feedback}>
          <Banner
            title={feedback.announcement}
            tone={state.phase === "error" ? "danger" : "neutral"}
          />
        </div>
      )}
      <span role="status" aria-live="polite" aria-atomic="true" className="visually-hidden">
        {feedback.announcement}
      </span>
    </div>
  )
}
