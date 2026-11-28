import processorUrl from "./dictation-processor.js?url&no-inline"

const SAMPLE_RATE = 16_000

function encodePcm(input: Float32Array, sourceRate: number) {
  const ratio = sourceRate / SAMPLE_RATE
  const output = new Int16Array(Math.round(input.length / ratio))
  for (let index = 0; index < output.length; index++) {
    const start = Math.min(input.length - 1, Math.round(index * ratio))
    const end = Math.min(input.length, Math.max(start + 1, Math.round((index + 1) * ratio)))
    let sum = 0
    for (let sample = start; sample < end; sample++) sum += input[sample] ?? 0
    output[index] = Math.round(Math.max(-1, Math.min(1, sum / (end - start))) * 32767)
  }
  return output.buffer
}

function wave(chunks: readonly ArrayBuffer[], bytes: number) {
  const header = new ArrayBuffer(44)
  const view = new DataView(header)
  const label = (offset: number, text: string) =>
    new Uint8Array(header, offset, text.length).set(new TextEncoder().encode(text))
  label(0, "RIFF")
  view.setUint32(4, bytes + 36, true)
  label(8, "WAVEfmt ")
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, SAMPLE_RATE, true)
  view.setUint32(28, SAMPLE_RATE * 2, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  label(36, "data")
  view.setUint32(40, bytes, true)
  return new Blob([header, ...chunks], { type: "audio/wav" })
}

export async function previewAudio(
  stream: MediaStream,
  signal: AbortSignal,
  onClip: (clip: Blob) => Promise<void>,
) {
  if (signal.aborted || typeof AudioWorkletNode !== "function") return
  const context = new AudioContext()
  const close = () => void context.close().catch(() => undefined)
  signal.addEventListener("abort", close, { once: true })
  try {
    await Promise.all([context.resume(), context.audioWorklet.addModule(processorUrl)])
    if (signal.aborted) return
    const node = new AudioWorkletNode(context, "dictation", {
      channelCount: 1,
      channelCountMode: "explicit",
      numberOfOutputs: 0,
    })
    const chunks: ArrayBuffer[] = []
    let bytes = 0
    let busy = false
    node.port.onmessage = async ({ data }: MessageEvent<Float32Array>) => {
      if (signal.aborted) return
      const chunk = encodePcm(data, context.sampleRate)
      chunks.push(chunk)
      bytes += chunk.byteLength
      if (busy) return
      busy = true
      await onClip(wave(chunks, bytes)).catch(() => undefined)
      busy = false
    }
    context.createMediaStreamSource(stream).connect(node)
    signal.addEventListener("abort", () => node.port.close(), { once: true })
  } catch {
    signal.removeEventListener("abort", close)
    if (!signal.aborted) close()
  }
}
