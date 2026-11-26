const actionPreference = matchMedia("(prefers-reduced-motion: reduce)")
document.addEventListener("pointerdown", () => { document.documentElement.dataset.actionInput = "pointer" }, true)
document.addEventListener("keydown", () => { document.documentElement.dataset.actionInput = "keyboard" }, true)

function pointerFeedback(event) {
  if (!event || document.hidden || actionPreference.matches) return false
  if (event.type === "click") return Boolean(event.pointerType || event.detail > 0)
  return event.type.startsWith("pointer") || document.documentElement.dataset.actionInput === "pointer" &&
    ["change", "submit"].includes(event.type)
}

function savedLabel(product, kept) {
  return t(kept ? "unsaveItem" : "savedItem") + " · " + localName(product, "name")
}

function updateSavedCount(direction) {
  const output = $("#saved-count")
  if (output.textContent === String(saved.size)) return
  const digit = document.createElement("span")
  if (direction) digit.dataset.countMotion = direction
  digit.textContent = saved.size
  output.replaceChildren(digit)
}

function toggleSaved(button, event) {
  const id = button.dataset.save
  const product = products.find(item => item.id === id)
  if (!product) return
  const kept = !saved.has(id)
  if (kept) saved.add(id)
  else saved.delete(id)
  writeSaved()
  const moving = pointerFeedback(event)
  if (moving) button.dataset.saveMotion = kept ? "add" : "remove"
  else delete button.dataset.saveMotion
  button.setAttribute("aria-pressed", String(kept))
  button.setAttribute("aria-label", savedLabel(product, kept))
  updateSavedCount(moving && (kept ? "up" : "down"))
  if (savedOnly) {
    const hearts = Array.from(document.querySelectorAll(".product-card [data-save]"))
    const index = hearts.indexOf(button)
    withResultMotion(renderResults,event)
    const remaining = document.querySelectorAll(".product-card [data-save]")
    ;(remaining[Math.min(index,remaining.length-1)] || $("#saved")).focus({preventScroll:true})
  } else {
    button.focus({preventScroll:true})
  }
}
