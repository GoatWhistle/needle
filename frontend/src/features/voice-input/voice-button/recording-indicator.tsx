import { useEffect, useRef, useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { useReducedMotion } from "@/shared/motion"
import { Icon } from "@/shared/ui"
import { SECOND_MS } from "../record-clip"
import type { VoiceState } from "../use-voice-recorder"
import styles from "./voice-button.module.css"

function observeInput(stream: MediaStream, bar: HTMLElement): (() => void) | undefined {
  if (typeof AudioContext !== "function") return
  const context = new AudioContext()
  try {
    const source = context.createMediaStreamSource(stream)
    const analyser = context.createAnalyser()
    analyser.fftSize = 256
    source.connect(analyser)
    const samples = new Float32Array(analyser.fftSize)
    let frame = requestAnimationFrame(draw)
    function draw() {
      analyser.getFloatTimeDomainData(samples)
      const power = samples.reduce((sum, sample) => sum + sample * sample, 0) / samples.length
      bar.style.transform = `scaleX(${Math.min(1, 0.1 + Math.sqrt(power) * 5)})`
      frame = requestAnimationFrame(draw)
    }
    return () => {
      cancelAnimationFrame(frame)
      source.disconnect()
      void context.close().catch(() => undefined)
    }
  } catch {
    void context.close().catch(() => undefined)
    return undefined
  }
}

type RecordingState = Extract<VoiceState, { phase: "recording" }>

export function RecordingIndicator({
  stream,
  startedAt,
  maxSeconds,
}: Omit<RecordingState, "phase"> & { readonly maxSeconds: number }) {
  const { t } = useTranslation()
  const bar = useRef<HTMLSpanElement>(null)
  const [seconds, setSeconds] = useState(0)
  const reduced = useReducedMotion()
  useEffect(() => {
    const timer = window.setInterval(() => {
      setSeconds(Math.min(maxSeconds, Math.floor((performance.now() - startedAt) / SECOND_MS)))
    }, SECOND_MS)
    return () => window.clearInterval(timer)
  }, [startedAt, maxSeconds])

  useEffect(() => {
    if (bar.current && !reduced) return observeInput(stream, bar.current)
    return undefined
  }, [stream, reduced])

  return (
    <span className={styles.indicator} aria-hidden="true">
      <Icon name="stop" size="sm" />
      <span className={styles.timer}>{t("search:voice.timer", { seconds })}</span>
      <span className={styles.level}>
        <span className={styles.levelFill} ref={bar} />
      </span>
    </span>
  )
}
