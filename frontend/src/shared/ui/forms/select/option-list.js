const optionListsInMotion = new Set()
let pointerListAction = false
const listMotionPreference = window.matchMedia?.("(prefers-reduced-motion: reduce)")

function finishOptionListMotion() {
  for (const list of optionListsInMotion) list.finishMotion()
}

document.addEventListener(
  "pointerdown",
  () => {
    pointerListAction = true
  },
  true,
)
document.addEventListener(
  "keydown",
  () => {
    pointerListAction = false
    finishOptionListMotion()
  },
  true,
)
listMotionPreference?.addEventListener("change", finishOptionListMotion)
window.addEventListener("blur", finishOptionListMotion)

class NeedleOptionList extends HTMLElement {
  showList(position) {
    const opening = this.hidden || this.inert
    this.inert = false
    this.hidden = false
    if (this.hasAttribute("popover")) this.showPopover()
    position()
    if (opening && !this.inert) this.animatePresence(true)
  }

  hideList(immediate = false) {
    if (immediate) {
      this.inert = true
      this.finishMotion()
    } else if (!this.hidden && !this.inert) {
      this.inert = true
      this.animatePresence(false)
    }
  }

  animatePresence(opening) {
    if (!pointerListAction || listMotionPreference?.matches || !this.animate || document.hidden) {
      this.finishMotion()
      return
    }
    const style = getComputedStyle(this)
    const duration = style.getPropertyValue(opening ? "--dur-fast" : "--dur-fast-exit").trim()
    const ms = duration.endsWith("ms") ? parseFloat(duration) : parseFloat(duration) * 1000
    if (!Number.isFinite(ms) || ms <= 0) {
      this.finishMotion()
      return
    }
    const sign = this.dataset.side === "above" ? "" : "-"
    const shift = style.getPropertyValue("--shift-anchor").trim()
    const closed = { opacity: 0, transform: `translateY(${sign}${shift})` }
    const open = { opacity: 1, transform: "none" }
    const from = this.motion
      ? { opacity: Number(style.opacity), transform: style.transform }
      : opening
        ? closed
        : open
    const to = opening ? open : closed
    this.motion?.cancel()
    const motion = this.animate([from, to], {
      duration: ms * Math.abs(to.opacity - from.opacity),
      easing: style.getPropertyValue("--ease-out").trim(),
    })
    this.motion = motion
    optionListsInMotion.add(this)
    motion.onfinish = () => {
      if (this.motion === motion) this.finishMotion()
    }
  }

  finishMotion() {
    this.motion?.cancel()
    this.motion = null
    optionListsInMotion.delete(this)
    if (!this.inert) return
    this.hidden = true
    if (this.isConnected && this.hasAttribute("popover")) this.hidePopover()
  }

  disconnectedCallback() {
    this.hideList(true)
  }
}

if (!customElements.get("needle-option-list")) {
  customElements.define("needle-option-list", NeedleOptionList)
}
