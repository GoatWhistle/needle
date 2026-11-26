import { loadWordmark } from "./material.js"
import { drawDisc } from "./projection.js"

const initialOrbit = -.12
const initialPitch = .74
const validDiameters = new Set([115, 120, 125, 150])

class NeedleDisc extends HTMLElement {
  static observedAttributes = ["diameter", "exploded", "label-hub", "label-mesh", "label-base"]

  constructor() {
    super()
    this.orbit = initialOrbit
    this.pitch = initialPitch
    this.split = 0
    this.frame = 0
    this.transition = null
    this.pointer = null
    this.motion = matchMedia("(prefers-reduced-motion: reduce)")
    const shadow = this.attachShadow({ mode: "open" })
    const style = document.createElement("style")
    style.textContent = ":host{display:block;position:relative;touch-action:pan-y;user-select:none;cursor:grab}:host([data-dragging]){cursor:grabbing}canvas{display:block;width:100%;height:100%;position:absolute;inset:0;pointer-events:none}"
    this.canvas = document.createElement("canvas")
    this.canvas.setAttribute("aria-hidden", "true")
    shadow.append(style, this.canvas)
    this.ctx = this.canvas.getContext("2d")
  }

  connectedCallback() {
    if (!this.ctx) return
    this.events = new AbortController()
    const options = { signal: this.events.signal }
    this.addEventListener("pointerdown", this.start, options)
    this.addEventListener("pointermove", this.move, options)
    for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) {
      this.addEventListener(event, this.stop, options)
    }
    this.addEventListener("keydown", this.keys, options)
    this.addEventListener("needle:rotate", this.turn, options)
    this.motion.addEventListener("change", this.preference, options)
    this.resize = new ResizeObserver(this.requestDraw)
    this.resize.observe(this)
    loadWordmark().then(this.requestDraw)
    document.fonts.ready.then(this.requestDraw)
    this.split = this.target
    this.requestDraw()
  }

  disconnectedCallback() {
    this.events?.abort()
    this.resize?.disconnect()
    this.pointer = null
    this.transition = null
    this.removeAttribute("data-dragging")
    cancelAnimationFrame(this.frame)
    this.frame = 0
  }

  get target() {
    return this.getAttribute("exploded") === "true" ? 1 : 0
  }

  attributeChangedCallback(name, previous, next) {
    if (!this.isConnected || previous === next || !this.ctx) return
    if (name === "exploded") {
      this.advance(performance.now())
      const instant = this.motion.matches || this.closest('[data-instant="true"], [data-modality="keyboard"]')
      const duration = instant ? 0 : parseFloat(getComputedStyle(this).getPropertyValue("--dur-panel")) || 0
      this.transition = duration && this.dataset.ready
        ? { start: performance.now(), duration, from: this.split, to: this.target }
        : null
      if (!this.transition) this.split = this.target
    }
    this.requestDraw()
  }

  preference = () => {
    if (this.motion.matches) {
      this.transition = null
      this.split = this.target
      this.requestDraw()
    }
  }

  advance(time) {
    if (!this.transition) return
    const { start, duration, from, to } = this.transition
    const t = Math.min(1, Math.max(0, (time - start) / duration))
    this.split = from + (to - from) * (1 - (1 - t) ** 3)
    if (t === 1) this.transition = null
  }

  requestDraw = () => {
    if (this.isConnected && !this.frame) this.frame = requestAnimationFrame(this.draw)
  }

  draw = time => {
    this.frame = 0
    const width = this.clientWidth
    const height = this.clientHeight
    if (!width || !height) return
    const dpr = Math.min(devicePixelRatio || 1, 2)
    const pixelsX = Math.round(width * dpr)
    const pixelsY = Math.round(height * dpr)
    if (this.canvas.width !== pixelsX || this.canvas.height !== pixelsY) {
      this.canvas.width = pixelsX
      this.canvas.height = pixelsY
    }
    this.ctx.setTransform(pixelsX / width, 0, 0, pixelsY / height, 0, 0)
    this.advance(time)
    const value = Number(this.getAttribute("diameter"))
    const labels = [this.getAttribute("label-hub"), this.getAttribute("label-mesh"), this.getAttribute("label-base")]
    drawDisc(this.ctx, width, height, validDiameters.has(value) ? value : 120, this.orbit, this.pitch, this.split, labels)
    this.dataset.ready = "true"
    this.dataset.angle = [this.orbit.toFixed(3), this.pitch.toFixed(3)].join(",")
    this.dataset.split = this.split.toFixed(3)
    if (this.transition) this.requestDraw()
  }

  rotate(x, y) {
    this.orbit = (this.orbit + x) % (Math.PI * 2)
    this.pitch = Math.max(.16, Math.min(1.38, this.pitch + y))
    this.requestDraw()
  }

  turn = () => this.rotate(Math.PI / 5, 0)

  keys = event => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return
    switch (event.key) {
      case "ArrowLeft": this.rotate(-Math.PI / 12, 0); break
      case "ArrowRight": this.rotate(Math.PI / 12, 0); break
      case "ArrowUp": this.rotate(0, .11); break
      case "ArrowDown": this.rotate(0, -.11); break
      case "Home":
        this.orbit = initialOrbit
        this.pitch = initialPitch
        this.requestDraw()
        break
      default: return
    }
    event.preventDefault()
  }

  start = event => {
    if (!event.isPrimary || event.button !== 0 || this.pointer) return
    this.pointer = { id: event.pointerId, x: event.clientX, y: event.clientY, active: false }
    this.setPointerCapture(event.pointerId)
    if (event.pointerType === "mouse") this.focus({ preventScroll: true })
  }

  move = event => {
    const pointer = this.pointer
    if (!pointer || event.pointerId !== pointer.id) return
    const dx = event.clientX - pointer.x
    const dy = event.clientY - pointer.y
    if (!pointer.active) {
      if (Math.hypot(dx, dy) < 4) return
      if (event.pointerType === "touch" && Math.abs(dy) > Math.abs(dx)) {
        this.stop(event)
        return
      }
      pointer.active = true
      this.dataset.dragging = "true"
    }
    pointer.x = event.clientX
    pointer.y = event.clientY
    this.rotate(dx / Math.max(75, this.clientWidth * .45), -dy / Math.max(95, this.clientHeight))
  }

  stop = event => {
    if (event.pointerId !== this.pointer?.id) return
    this.pointer = null
    this.removeAttribute("data-dragging")
    if (this.hasPointerCapture(event.pointerId)) this.releasePointerCapture(event.pointerId)
  }
}

if (!customElements.get("needle-disc")) customElements.define("needle-disc", NeedleDisc)
