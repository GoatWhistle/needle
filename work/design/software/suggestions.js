function suggestionCount(total) {
  const forms = t("assist").count
  return total + " " + (forms[new Intl.PluralRules(locale).select(total)] || forms.other)
}

function highlightedTitle(title, terms) {
  return title.split(/([\p{L}\d]+)/u).map(part => {
    const word = normalize(part)
    const hit = terms.find(term => word.startsWith(term))
    if (!hit) return clean(part)
    return "<mark>" + clean(part.slice(0, hit.length)) + "</mark>" + clean(part.slice(hit.length))
  }).join("")
}

function suggestionGroups(raw) {
  const assist = t("assist")
  const {conditions:criteria, correction} = interpretQuery(raw)
  const terms = tokensOf(correction?.corrected || raw)
  if (raw && !terms.length) return []
  const matches = label => terms.every(term => tokensOf(label).some(word => word.startsWith(term)))
  const counted = row => {
    const total = partition(parseQuery(row.value), false).exact.length
    return total ? [{...row, detail:suggestionCount(total)}] : []
  }
  const categories = ["office","security"].filter(key => matches([t(key), ...words(key)].join(" ")))
    .flatMap(key => counted({label:t(key), value:assist[key + "Query"], glyph:"layers"}))
  const queryValues = [...t("examples")]
  if (raw) queryValues.push(...platforms.filter(platform => matches(platform)))
  if (correction) queryValues.unshift(correction.corrected)
  const prompts = [...new Set(queryValues)].filter(v => matches(v) && !categories.some(row => normalize(row.value) === normalize(v)))
    .flatMap(value => counted({label:value, value, glyph:"search"})).slice(0,3)
  const meaningful = Object.values(criteria).some(value => value !== "" && value !== false && value !== null)
  const catalogueHits = raw && meaningful ? partition(criteria, false).exact : []
  const names = (raw ? [...new Set([...products.filter(p => matches(productText(p).join(" "))), ...catalogueHits])] : products)
    .slice(0, raw ? 4 : 2).map(p => ({label:localName(p,"name"), value:localName(p,"name"), detail:localName(p,"vendor"), image:p.image}))
  return raw ? [[assist.programs,names], [assist.sections,categories], [assist.queries,prompts]] :
    [[assist.queries,prompts], [assist.sections,categories], [assist.programs,names]]
}

function suggestionOption(row, terms, index) {
  const art = row.image ? '<img decoding="async" src="' + clean(row.image) + '" alt="">' : icon(row.glyph)
  const name = highlightedTitle(row.label, terms)
  const detail = row.image ? '<small>' + highlightedTitle(row.detail, terms) + '</small>' : ""
  const total = row.image ? "" : '<span class="sg-count">' + clean(row.detail) + '</span>'
  return '<li role="option" id="suggest-' + index + '" aria-selected="false" data-suggestion="' + index + '">' +
    '<span class="sg-art">' + art + '</span><span class="sg-copy"><span>' + name + '</span>' + detail + '</span>' +
    total + '<span class="sg-arrow">' + icon("right") + '</span></li>'
}

function sizeSuggestions() {
  const list = $("#suggestions")
  if (list.hidden) return
  const mobile = matchMedia("(max-width:47.99rem)").matches
  const viewport = window.visualViewport
  const top = viewport?.offsetTop || 0
  $(".search-area").style.setProperty("--suggestion-top",top+"px")
  const box = $("#query-form").getBoundingClientRect()
  const availableAbove = box.top - top - 12
  const belowAnchor = mobile ? $(".search-area").getBoundingClientRect().bottom : box.bottom + 12
  const availableBelow = top + (viewport?.height || window.innerHeight) - belowAnchor
  const above = !mobile && availableBelow < 160 && availableAbove > availableBelow
  list.dataset.side = above ? "above" : "below"
  list.style.setProperty("--suggestion-space", Math.max(48, above ? availableAbove : availableBelow) + "px")
}

function showSuggestions(force = false) {
  const input = $("#query-input")
  const raw = input.value.trim()
  if (!force && raw === query) { closeSuggestions(); return }
  const groups = suggestionGroups(raw).filter(([,items]) => items.length)
  if (!groups.length) { closeSuggestions(); return }
  const terms = tokensOf(raw).sort((a,b) => b.length - a.length)
  const list = $("#suggestions")
  suggestions = []
  chosenSuggestion = -1
  list.innerHTML = groups.map(([label,rows]) => {
    const items = rows.map(row => suggestionOption(row, terms, suggestions.push(row.value) - 1)).join("")
    return '<li class="sg-group" role="presentation"><div role="group" aria-label="' + clean(label) + '"><span class="sg-label" aria-hidden="true">' +
      clean(label) + '</span><ul role="presentation">' + items + '</ul></div></li>'
  }).join("")
  list.scrollTop = 0
  input.setAttribute("aria-expanded","true")
  input.removeAttribute("aria-activedescendant")
  list.showList(sizeSuggestions)
}

function closeSuggestions() {
  suggestions = []
  chosenSuggestion = -1
  $("#suggestions").hideList()
  $("#query-input").setAttribute("aria-expanded","false")
  $("#query-input").removeAttribute("aria-activedescendant")
}

function moveSuggestion(delta) {
  const list = $("#suggestions")
  if (list.hidden) showSuggestions(true)
  if (!suggestions.length) return false
  const current = chosenSuggestion < 0 && delta < 0 ? 0 : chosenSuggestion
  chosenSuggestion = (current + delta + suggestions.length) % suggestions.length
  for (const option of list.querySelectorAll("[data-suggestion]")) {
    option.setAttribute("aria-selected", String(Number(option.dataset.suggestion) === chosenSuggestion))
  }
  const active = $("#suggest-" + chosenSuggestion)
  $("#query-input").setAttribute("aria-activedescendant", active.id)
  const box = list.getBoundingClientRect()
  const selection = active.getBoundingClientRect()
  if (selection.top < box.top) list.scrollTop -= box.top - selection.top
  if (selection.bottom > box.bottom) list.scrollTop += selection.bottom - box.bottom
  return true
}

function pickSuggestion(index, event) {
  const value = suggestions[index]
  if (value === undefined) return false
  selectQuery(value, event)
  const input = $("#query-input")
  if (event?.type === "click" && matchMedia("(pointer:coarse)").matches) input.blur()
  else input.focus({preventScroll:true})
  return true
}

window.addEventListener("resize",sizeSuggestions)
window.visualViewport?.addEventListener("resize",sizeSuggestions)
window.visualViewport?.addEventListener("scroll",sizeSuggestions)
