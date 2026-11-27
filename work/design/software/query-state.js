let lastCorrection = null
let literalQuery = false
let undoEntry = null
let lastSearch = null
const sharedKeys = ["q","sort","literal","filters",...Object.keys(blank())]

let shareAttempt = 0
let shareTimer
function resetShareFeedback() {
  ++shareAttempt
  clearTimeout(shareTimer)
  const feedback = $("#share-feedback")
  delete feedback.dataset.arriving
  delete feedback.dataset.leaving
  feedback.replaceChildren()
}
async function dismissSharedLink(feedback, attempt, event) {
  if (attempt !== shareAttempt) return
  delete feedback.dataset.arriving
  if (pointerFeedback(event) && document.documentElement.dataset.actionInput === "pointer") {
    feedback.dataset.leaving = ""
    await Promise.allSettled((feedback.getAnimations?.() || []).map(animation => animation.finished))
  }
  if (attempt === shareAttempt) resetShareFeedback()
}
async function copySelection(event) {
  resetShareFeedback()
  const attempt = shareAttempt
  const url = new URL("/demo",location.origin)
  url.search = sharedSearch()
  const feedback = $("#share-feedback")
  try {
    await navigator.clipboard.writeText(url.href)
    if (attempt !== shareAttempt || url.search.slice(1) !== sharedSearch()) return
    if (pointerFeedback(event)) feedback.dataset.arriving = ""
    feedback.textContent = t("copied")
    shareTimer = setTimeout(() => dismissSharedLink(feedback,attempt,event),3500)
  } catch {
    if (attempt !== shareAttempt || url.search.slice(1) !== sharedSearch()) return
    feedback.innerHTML = '<label>'+clean(t("copyManually"))+'<input type="url" readonly></label>'
    const field = feedback.querySelector("input")
    field.value = url.href
    field.focus()
    field.select()
  }
}

function sharedSearch() {
  const params = new URLSearchParams()
  if (query !== t("defaultQuery") || literalQuery) params.set("q",query)
  if (literalQuery) params.set("literal","1")
  if (JSON.stringify(interpretQuery(query,!literalQuery).conditions) !== JSON.stringify(conditions)) {
    params.set("filters","1")
    for (const [key,value] of Object.entries(conditions)) {
      if (value !== blank()[key]) params.set(key,String(value))
    }
  }
  if (sort !== "match") params.set("sort",sort)
  return params.toString()
}

function publishSearch() {
  if (savedOnly) return
  const search = sharedSearch()
  if (search === lastSearch) return
  lastSearch = search
  if (window.parent !== window) {
    window.parent.postMessage({type:"needle:query",search},location.origin)
  } else {
    const next = new URL(location.href)
    for (const key of sharedKeys) next.searchParams.delete(key)
    for (const [key,value] of new URLSearchParams(search)) next.searchParams.set(key,value)
    history.pushState(null,"",next)
  }
}

function restoreSearch(search) {
  const p = new URLSearchParams(search)
  const selected = new URLSearchParams()
  for (const key of sharedKeys) if (p.has(key)) selected.set(key,p.get(key))
  if (lastSearch !== null && new URLSearchParams(lastSearch).size === selected.size &&
      [...selected].every(([key,value]) => new URLSearchParams(lastSearch).get(key) === value)) return
  query = (p.get("q") ?? t("defaultQuery")).slice(0,400)
  literalQuery = p.get("literal") === "1"
  const result = interpretQuery(query,!literalQuery)
  conditions = result.conditions
  lastCorrection = result.correction
  if (p.get("filters") === "1") {
    conditions = blank()
    if (["office","security"].includes(p.get("category"))) conditions.category=p.get("category")
    if (["business","home"].includes(p.get("audience"))) conditions.audience=p.get("audience")
    const requested = platformList(p.get("platform") || "")
    if (requested.length && requested.every(platform => platforms.includes(platform))) conditions.platform=requested.join(p.get("platform").includes(anyPlatformSeparator) ? anyPlatformSeparator : ", ")
    const floor = Number(p.get("floor"))
    if (p.has("floor") && Number.isFinite(floor) && floor >= 0) conditions.floor=floor
    conditions.cheap = p.get("cheap") === "true"
    const budget = Number(p.get("budget"))
    if (p.has("budget") && Number.isFinite(budget) && budget >= 0) conditions.budget=budget
    conditions.known = p.get("known") === "true"
    conditions.text = (p.get("text") || "").slice(0,400)
    lastCorrection = null
  }
  sort = ["price","name"].includes(p.get("sort")) ? p.get("sort") : "match"
  $("#sort").value = sort
  $("#sort").parentElement.refresh?.()
  undoEntry = null
  beforeSaved = null
  savedOnly = false
  lastSearch = selected.toString()
  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close()
  redraw()
}
