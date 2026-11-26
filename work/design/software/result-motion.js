const withResultMotion = (() => {
  const cards = "article[data-id]"
  const chipSelector = "#conditions [data-remove]"
  const playing = new Set()

  function stop() {
    for (const finish of playing) finish()
  }

  document.addEventListener("keydown", stop, true)
  document.addEventListener("click", event => {
    if (event.target.closest?.('[data-detail], [aria-haspopup="dialog"], [data-close], #show-filters')) stop()
  }, true)
  window.addEventListener("resize", stop)
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop() })
  actionPreference.addEventListener("change", stop)

  function unobstructed() {
    return !document.hidden && !document.querySelector("dialog[open], html[data-transfer]")
  }

  function visible(rect) {
    return rect.width > 0 && rect.height > 0 && rect.right > 0 && rect.bottom > 0 &&
      rect.left < innerWidth && rect.top < innerHeight
  }

  function factsOf(card) {
    return new Map(Array.from(card.querySelectorAll("[data-match]"), fact => [
      fact.dataset.match + "|" + fact.textContent.trim(), fact,
    ]))
  }

  function measure() {
    return new Map(Array.from(document.querySelectorAll(cards), node => [
      node.dataset.id, { node, rect: node.getBoundingClientRect(), facts: factsOf(node) },
    ]))
  }

  function timing() {
    const style = getComputedStyle(document.documentElement)
    const duration = token => {
      const value = style.getPropertyValue(token).trim()
      return value.endsWith("ms") ? parseFloat(value) : parseFloat(value) * 1000
    }
    return {
      duration: duration("--dur-base"), fast: duration("--dur-fast"), exit: duration("--dur-fast-exit"), stagger: duration("--stagger"),
      easing: style.getPropertyValue("--ease-out").trim(), rise: style.getPropertyValue("--shift-rise").trim(),
    }
  }

  function play(node, frames, options, remove = false) {
    const animation = node.animate(frames, options)
    function finish() {
      if (!playing.delete(finish)) return
      animation.cancel()
      if (remove) node.remove()
    }
    playing.add(finish)
    animation.onfinish = animation.oncancel = finish
  }

  function leave({ node, rect }, options, snapshot) {
    const ghost = snapshot || node.cloneNode(true)
    for (const element of [ghost, ...ghost.querySelectorAll("*")]) {
      for (const key of element.getAttributeNames()) {
        if (key.startsWith("data-") || ["id", "name", "for", "role", "aria-live"].includes(key)) element.removeAttribute(key)
      }
    }
    ghost.inert = true
    ghost.setAttribute("aria-hidden", "true")
    ghost.classList.add("result-motion-ghost")
    Object.assign(ghost.style, {
      left: rect.left + scrollX + "px", top: rect.top + scrollY + "px",
      width: rect.width + "px", height: rect.height + "px",
    })
    document.body.append(ghost)
    play(ghost, [{ opacity: 0.7 }, { opacity: 0 }], options, true)
  }

  function part(node) {
    if (!node || !node.textContent.trim()) return null
    const rect = node.getBoundingClientRect()
    return visible(rect) ? { node, rect, text: node.textContent } : null
  }

  function chipPositions() {
    const container = document.getElementById("conditions")
    const bounds = container.getBoundingClientRect()
    const clipped = getComputedStyle(container).overflowX !== "visible"
    const entries = new Map()
    for (const chip of document.querySelectorAll(chipSelector)) {
      const rect = chip.getBoundingClientRect()
      const inView = visible(rect) && (!clipped || rect.left >= bounds.left - 1 && rect.right <= bounds.right + 1)
      entries.set(chip.dataset.remove, {node:chip, rect, inView, text:chip.textContent})
    }
    return entries
  }

  function revealFact(fact, options) {
    const line = document.createElement("i")
    line.className = "result-match-pulse"
    line.setAttribute("aria-hidden", "true")
    fact.append(line)
    play(line, [{ opacity: 0.85, transform: "scaleX(0.55)" }, { opacity: 0, transform: "scaleX(1)" }], options, true)
  }

  function focusReturn() {
    const current = document.activeElement
    const card = current?.closest(cards)
    if (!card) return
    const target = current.closest("button, a, input, select")
    if (!target) return
    const attribute = target.getAttributeNames().find(name => name.startsWith("data-"))
    const selector = attribute ? `[${CSS.escape(attribute)}="${CSS.escape(target.getAttribute(attribute))}"]` : target.localName
    const index = Array.from(card.querySelectorAll(selector)).indexOf(target)
    return () => {
      if (target.isConnected || document.activeElement !== document.body) return
      const replacement = document.querySelector(`article[data-id="${CSS.escape(card.dataset.id)}"]`)
      replacement?.querySelectorAll(selector)[index]?.focus({ preventScroll: true })
    }
  }

  return function withResultMotion(update, event, { chips = false } = {}) {
    const restore = focusReturn()
    const enabled = typeof Element.prototype.animate === "function" && pointerFeedback(event) && unobstructed()
    const before = enabled && measure()
    const oldChips = enabled && chips && chipPositions()
    const oldNotice = enabled && chips && part($("#query-notice"))
    const noticeCopy = oldNotice && oldNotice.node.cloneNode(true)
    const oldEmpty = enabled && part($("#exact-results .empty"))
    stop()
    const result = update()
    restore?.()
    if (!enabled || !unobstructed()) return result
    const after = measure()
    const { duration, fast, exit, stagger, easing, rise } = timing()
    const move = { duration, easing }
    const fade = { duration: fast, easing }
    const dismiss = { duration: exit, easing }
    const appear = [{ opacity: 0, transform: `translateY(${rise})` }, { opacity: 1, transform: "none" }]
    for (const [id, next] of after) {
      if (!visible(next.rect)) continue
      const prior = before.get(id)
      if (prior && visible(prior.rect)) {
        const x = prior.rect.left - next.rect.left
        const y = prior.rect.top - next.rect.top
        if (Math.abs(x) + Math.abs(y) >= 1) {
          play(next.node, [{ transform: `translate(${x}px,${y}px)` }, { transform: "none" }], move)
        }
      } else play(next.node, appear, fade)
      if (chips) {
        for (const [key, fact] of next.facts) {
          if (!prior?.facts.has(key) && visible(fact.getBoundingClientRect())) revealFact(fact, move)
        }
      }
    }
    for (const [id, prior] of before) {
      if (!after.has(id) && visible(prior.rect)) leave(prior, dismiss)
    }
    if (oldChips) {
      let index = 0
      const current = chipPositions()
      for (const [key, next] of current) {
        if (!next.inView) continue
        const prior = oldChips.get(key)
        if (!prior || prior.text !== next.text) {
          play(next.node, appear, { ...fade, delay: Math.min(index++, 2) * stagger, fill: "backwards" })
        } else if (prior.inView) {
          const x = prior.rect.left - next.rect.left
          const y = prior.rect.top - next.rect.top
          if (Math.abs(x) + Math.abs(y) >= 1) play(next.node, [{ transform: `translate(${x}px,${y}px)` }, { transform: "none" }], move)
        }
      }
      for (const [key, prior] of oldChips) {
        if (!current.has(key) && prior.inView) leave(prior, dismiss)
      }
      const notice = part($("#query-notice"))
      if (notice && notice.text !== oldNotice?.text) play(notice.node, appear, fade)
      if (oldNotice && !notice) leave(oldNotice, dismiss, noticeCopy)
    }
    const empty = part($("#exact-results .empty"))
    if (empty && !oldEmpty) play(empty.node, appear, fade)
    if (!empty && oldEmpty) leave(oldEmpty, dismiss)
    return result
  }
})()
