import { vi } from "vitest"

class TestRecorder extends EventTarget {
  static isTypeSupported = () => true

  state: RecordingState = "inactive"
  mimeType = "audio/webm;codecs=opus"

  start() {
    this.state = "recording"
  }

  stop() {
    this.state = "inactive"
    queueMicrotask(() => {
      this.dispatchEvent(
        Object.assign(new Event("dataavailable"), {
          data: new Blob(["voice"], { type: this.mimeType }),
        }),
      )
      this.dispatchEvent(new Event("stop"))
    })
  }
}

export function fakeMedia() {
  const stopTrack = vi.fn()
  const stream = { getTracks: () => [{ stop: stopTrack }] } as unknown as MediaStream
  const requestPermission = vi.fn<() => Promise<MediaStream>>().mockResolvedValue(stream)

  vi.stubGlobal("isSecureContext", true)
  vi.stubGlobal("MediaRecorder", TestRecorder)
  vi.stubGlobal("navigator", { mediaDevices: { getUserMedia: requestPermission } })
  return { stopTrack, stream, requestPermission }
}

export function pending<T>() {
  let resolve = (_value: T) => {}
  const promise = new Promise<T>((resolvePromise) => {
    resolve = resolvePromise
  })
  return { promise, resolve }
}
