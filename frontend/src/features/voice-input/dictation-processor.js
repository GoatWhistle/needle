class DictationProcessor extends AudioWorkletProcessor {
  samples = new Float32Array(Math.round(sampleRate * 0.75))
  offset = 0

  process(inputs) {
    const channel = inputs[0]?.[0]
    if (!channel) return true
    let consumed = 0
    while (consumed < channel.length) {
      const count = Math.min(channel.length - consumed, this.samples.length - this.offset)
      this.samples.set(channel.subarray(consumed, consumed + count), this.offset)
      this.offset += count
      consumed += count
      if (this.offset === this.samples.length) {
        const next = new Float32Array(this.samples.length)
        this.port.postMessage(this.samples, [this.samples.buffer])
        this.samples = next
        this.offset = 0
      }
    }
    return true
  }
}

registerProcessor("dictation", DictationProcessor)
