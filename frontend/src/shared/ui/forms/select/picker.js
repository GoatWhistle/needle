let pickerSequence = 0

class NeedleSelect extends HTMLElement {
  connectedCallback() {
    this.mount()
    if (!this.trigger) queueMicrotask(() => this.isConnected && this.mount())
  }

  mount() {
    this.source = this.querySelector("select")
    if (this.trigger || !this.source) return
    const id = this.source.id || `needle-select-${++pickerSequence}`
    this.trigger = document.createElement("button")
    this.trigger.id = `${id}-trigger`
    this.trigger.type = "button"
    this.trigger.setAttribute("role", "combobox")
    this.trigger.setAttribute("aria-expanded", "false")
    this.panel = document.createElement("needle-option-list")
    this.panel.hidden = true
    this.panel.id = `${id}-options`
    if (this.panel.showPopover) this.panel.popover = "manual"
    this.panel.setAttribute("role", "listbox")
    this.trigger.setAttribute("aria-controls", this.panel.id)
    this.caption = this.trigger.appendChild(document.createElement("span"))
    this.append(this.trigger, this.panel)
    this.source.hidden = true
    this.refresh()
    this.observer = new MutationObserver(() => this.refresh())
    this.observer.observe(this.source, {
      attributes: true,
      childList: true,
      subtree: true,
      characterData: true,
    })
    this.trigger.onclick = () => (this.opened ? this.close() : this.open())
    this.trigger.onkeydown = (event) => this.keydown(event)
    this.trigger.onblur = () => this.close()
    this.panel.onmousedown = (event) => event.preventDefault()
    this.panel.onclick = (event) => {
      const row = event.target.closest('[role="option"]')
      if (row) this.choose(Array.from(this.panel.children).indexOf(row))
    }
  }

  disconnectedCallback() {
    if (!this.trigger) return
    this.close()
    this.observer.disconnect()
    this.trigger.remove()
    this.panel.remove()
    this.source.hidden = false
    this.trigger = null
  }

  focus(options) {
    this.mount()
    ;(this.trigger || this.source)?.focus(options)
  }

  refresh() {
    if (!this.trigger) return
    this.close()
    this.caption.textContent = this.source.selectedOptions[0]?.text || ""
    this.trigger.disabled = this.source.disabled
    const label =
      this.source.getAttribute("aria-label") || this.source.labels?.[0]?.textContent.trim()
    if (label) {
      this.trigger.setAttribute("aria-label", label)
      this.panel.setAttribute("aria-label", label)
    }
  }

  buildRows() {
    const options = Array.from(this.source.options)
    const rows = options.map((option, index) => {
      const row = document.createElement("div")
      row.id = `${this.panel.id}-${index}`
      row.setAttribute("role", "option")
      row.setAttribute("aria-label", option.text)
      row.setAttribute("aria-selected", String(option.selected))
      if (option.disabled) row.setAttribute("aria-disabled", "true")
      if (option.dataset.image) {
        const image = document.createElement("img")
        image.src = option.dataset.image
        image.alt = ""
        row.append(image)
      }
      const name = document.createElement("span")
      name.textContent = option.text
      if (option.dataset.publisher) {
        const publisher = document.createElement("small")
        publisher.textContent = option.dataset.publisher
        name.append(publisher)
      }
      row.append(name)
      return row
    })
    this.panel.replaceChildren(...rows)
    this.available = options.flatMap((option, i) => (option.disabled ? [] : [i]))
  }

  place() {
    const box = this.trigger.getBoundingClientRect()
    const view = window.visualViewport
    const x = view?.offsetLeft || 0
    const y = view?.offsetTop || 0
    const width = view?.width || document.documentElement.clientWidth
    const height = view?.height || document.documentElement.clientHeight
    if (box.bottom < y || box.top > y + height) return this.close()
    const style = getComputedStyle(this)
    const pad = parseFloat(style.getPropertyValue("--space-8"))
    const gap = parseFloat(style.getPropertyValue("--space-4"))
    const minimum = parseFloat(style.getPropertyValue("--sidebar-width"))
    const panelWidth = Math.min(Math.max(box.width, minimum), width - 2 * pad)
    const below = height + y - box.bottom - gap - pad
    const above = box.top - y - gap - pad
    this.panel.style.width = `${panelWidth}px`
    const flip = below < Math.min(this.panel.scrollHeight, minimum) && above > below
    this.panel.dataset.side = flip ? "above" : "below"
    const room = Math.max(0, flip ? above : below)
    this.panel.style.maxHeight = `min(${room}px, var(--field-max-width))`
    const anchor = this.dataset.align === "end" ? box.right - panelWidth : box.left
    this.panel.style.left = `${Math.max(x + pad, Math.min(anchor, x + width - panelWidth - pad))}px`
    this.panel.style.top = `${flip ? box.top - gap - this.panel.offsetHeight : box.bottom + gap}px`
  }

  open() {
    if (this.opened || this.source.disabled) return
    this.buildRows()
    if (!this.available.length) return
    this.opened = new AbortController()
    this.typedAt = Number.NEGATIVE_INFINITY
    const { signal } = this.opened
    this.trigger.focus({ preventScroll: true })
    this.trigger.setAttribute("aria-expanded", "true")
    this.panel.showList(() => this.place())
    const selected = this.source.selectedIndex
    this.highlight(this.available.includes(selected) ? selected : this.available[0])
    const capture = { capture: true, signal }
    document.addEventListener(
      "pointerdown",
      (event) => {
        if (!this.contains(event.target)) this.close()
      },
      capture,
    )
    document.addEventListener(
      "scroll",
      (event) => {
        if (event.target.contains(this)) this.place()
      },
      capture,
    )
    window.addEventListener("blur", () => this.close(), { signal })
    window.addEventListener("resize", () => this.place(), { signal })
    window.visualViewport?.addEventListener("resize", () => this.place(), { signal })
    this.closest("dialog")?.addEventListener("close", () => this.close(), { signal })
  }

  close() {
    if (!this.opened) return
    this.opened.abort()
    this.opened = null
    this.panel.hideList()
    this.trigger.setAttribute("aria-expanded", "false")
    this.trigger.removeAttribute("aria-activedescendant")
  }

  highlight(index) {
    const row = this.panel.children[index]
    if (!row) return
    this.panel.children[this.active]?.removeAttribute("data-active")
    this.active = index
    row.setAttribute("data-active", "")
    this.trigger.setAttribute("aria-activedescendant", row.id)
    const bounds = row.getBoundingClientRect()
    const panel = this.panel.getBoundingClientRect()
    if (bounds.bottom > panel.bottom) this.panel.scrollTop += bounds.bottom - panel.bottom
    if (bounds.top < panel.top) this.panel.scrollTop -= panel.top - bounds.top
  }

  choose(index) {
    if (!this.available.includes(index)) return
    this.close()
    if (this.source.selectedIndex === index) return
    this.source.selectedIndex = index
    this.refresh()
    this.source.dispatchEvent(new Event("input", { bubbles: true }))
    this.source.dispatchEvent(new Event("change", { bubbles: true }))
  }

  keydown(event) {
    const { key } = event
    if (key === "Tab") return this.close()
    if (key === "Escape" && this.opened) {
      event.preventDefault()
      event.stopPropagation()
      this.close()
      return
    }
    if (event.ctrlKey || event.metaKey || event.isComposing) return
    const navigation = ["ArrowUp", "ArrowDown", "Home", "End", "Enter", " "]
    if (!navigation.includes(key) && (key.length !== 1 || event.altKey)) return
    event.preventDefault()
    const wasOpen = Boolean(this.opened)
    this.open()
    if (!this.opened) return
    this.navigate(key, wasOpen)
  }

  navigate(key, wasOpen) {
    const values = this.available
    switch (key) {
      case "Enter":
      case " ":
        if (wasOpen) this.choose(this.active)
        return
      case "Home":
      case "End":
        this.highlight(key === "Home" ? values[0] : values.at(-1))
        return
      case "ArrowUp":
      case "ArrowDown": {
        if (!wasOpen) return
        const next = values.indexOf(this.active) + (key === "ArrowUp" ? -1 : 1)
        this.highlight(values[Math.max(0, Math.min(values.length - 1, next))])
        return
      }
      default:
        this.findPrefix(key)
    }
  }

  findPrefix(key) {
    const values = this.available
    const now = performance.now()
    this.queryPrefix = (now - this.typedAt < 650 ? this.queryPrefix : "") + key.toLocaleLowerCase()
    this.typedAt = now
    const cycle = [...this.queryPrefix].every((letter) => letter === this.queryPrefix[0])
    const term = cycle ? this.queryPrefix[0] : this.queryPrefix
    const start = cycle ? values.indexOf(this.active) + 1 : 0
    const ordered = [...values.slice(start), ...values.slice(0, start)]
    const match = ordered.find((i) =>
      this.source.options[i].text.toLocaleLowerCase().startsWith(term),
    )
    if (match !== undefined) this.highlight(match)
  }
}

if (!customElements.get("needle-select")) customElements.define("needle-select", NeedleSelect)
