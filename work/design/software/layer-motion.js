const layerClosures = new WeakMap()

document.addEventListener("keydown", () => {
  for (const dialog of document.querySelectorAll("dialog[data-layer-motion]")) {
    dialog.removeAttribute("data-layer-motion")
  }
}, true)

function setCatalogueLayerMotion(dialog, event) {
  const enabled = pointerFeedback(event) && !document.documentElement.hasAttribute("data-transfer")
  dialog.toggleAttribute("data-layer-motion", enabled)
  return enabled
}

function showCatalogueLayer(dialog, event) {
  layerClosures.delete(dialog)
  dialog.removeAttribute("data-layer-leaving")
  setCatalogueLayerMotion(dialog, event)
  if (!dialog.open) dialog.showModal()
}

function closeCatalogueLayer(dialog, event) {
  if (!dialog.open) return
  const committing = event?.type === "submit" || event?.target?.closest?.("[data-proof-change]")
  if (!setCatalogueLayerMotion(dialog, event) || committing) {
    layerClosures.delete(dialog)
    dialog.removeAttribute("data-layer-leaving")
    dialog.close()
    return
  }
  if (layerClosures.has(dialog)) return
  dialog.setAttribute("data-layer-leaving", "")
  const transitions = (dialog.getAnimations?.() || []).filter(animation =>
    animation.effect?.target === dialog && animation.transitionProperty === "opacity")
  if (!transitions.length) {
    dialog.close()
    dialog.removeAttribute("data-layer-leaving")
    return
  }
  const closure = Promise.allSettled(transitions.map(animation => animation.finished))
  layerClosures.set(dialog, closure)
  closure.then(() => {
    if (layerClosures.get(dialog) !== closure) return
    layerClosures.delete(dialog)
    if (dialog.open) dialog.close()
    dialog.removeAttribute("data-layer-leaving")
  })
}

function catalogueBackdrop(event) {
  const root = document.documentElement
  const dialog = event.target === root && root.hasAttribute("data-transfer")
    ? document.querySelector("#product-details[open]") : event.target
  if (!(dialog instanceof HTMLDialogElement) || !dialog.open) return null
  const box = dialog.getBoundingClientRect()
  return event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom
    ? dialog : null
}

let backdropPress
document.addEventListener("pointerdown", event => {
  backdropPress = event.isPrimary && event.button === 0 ? catalogueBackdrop(event) : null
}, true)
document.addEventListener("pointercancel", () => { backdropPress = null }, true)
document.addEventListener("click", event => {
  const dialog = backdropPress
  backdropPress = null
  if (!dialog || dialog !== catalogueBackdrop(event)) return
  if (dialog.id === "product-details") closeDialog(dialog,event)
  else closeCatalogueLayer(dialog,event)
})
