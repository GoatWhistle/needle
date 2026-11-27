const proofDialog = document.getElementById("proof-dialog")
const proofText = (key, values = {}) => catalog[locale].proof[key].replace(/\{(\w+)\}/g, (_, name) => String(values[name]))
const proofProduct = id => products.find(product => product.id === id)
let proofSubject = ""
let proofPeer = ""
let proofOpener
let proofReturnScope = ""

function proofButton(product) {
  return '<button type="button" class="proof-trigger" data-proof-open="'+clean(product.id)+'" aria-haspopup="dialog" aria-label="'+clean(proofText("why")+", "+localName(product,"name"))+'">'+icon("layers")+'<span>'+clean(proofText("why"))+'</span></button>'
}

function proofCandidates(target) {
  const baseline = partitionFor(conditions).exact
  if (target && baseline.some(p => p.id === target.id)) return []
  const choices = []
  for (const [key,label] of chipsFor(conditions)) {
    let next = {...conditions, [key]:blank()[key]}
    let action = proofText("drop",{value:label})
    if (key === "budget") {
      const available = partitionFor(next).exact.filter(p => p.priceFrom != null && p.priceFrom > conditions.budget)
      const candidate = target ? available.find(p => p.id === target.id) : available.sort((a,b) => a.priceFrom - b.priceFrom)[0]
      if (candidate) {
        next = {...conditions,budget:candidate.priceFrom}
        action = proofText("raise",{value:money(candidate.priceFrom)})
      }
    }
    const exact = partitionFor(next).exact
    if (exact.length <= baseline.length || (target && !exact.some(p => p.id === target.id))) continue
    choices.push({key,label:action,next,count:exact.length,gain:exact.length-baseline.length})
  }
  return choices
}

function proofAction(choice, target = "") {
  const count = proofText(target ? "newCount" : "exactCount", choice)
  return '<button type="button" class="proof-action" data-proof-change="'+clean(choice.key)+'" data-proof-target="'+clean(target)+'"><span>'+clean(choice.label)+'</span><small>'+clean(count)+'</small>'+icon("right")+'</button>'
}

function recoveryMarkup() {
  const emptySaved = savedOnly && !saved.size
  const choices = emptySaved ? [] : proofCandidates().slice(0,3)
  const examples = choices.length || savedOnly ? [] : t("examples").filter(raw => partitionFor(parseQuery(raw)).exact.length).slice(0,2)
  const hint = emptySaved ? t("saveHint") : choices.length ? proofText("emptyHint") : examples.length ? proofText("emptyExamples") : t(savedOnly ? "noSavedMatches" : "revise")
  return '<div class="empty proof-empty"><h3>'+clean(t(emptySaved ? "emptySaved" : "noResults"))+'</h3><p>'+clean(hint)+'</p><div class="proof-actions">'+
    choices.map(choice => proofAction(choice)).join("") +
    examples.map(raw => '<button type="button" class="proof-action" data-proof-example="'+clean(raw)+'"><span>'+clean(raw)+'</span>'+icon("right")+'</button>').join("")+
    '</div><button type="button" class="link" data-browse>'+clean(t("browse"))+'</button></div>'
}

function evidenceFor(product) {
  const c = conditions
  const price = product.priceFrom
  const missing = platformList(c.platform).filter(platform => !product.platforms.includes(platform))
  const platformMet = !missing.length
  const textMet = textMatches(product, c.text)
  const status = (active,match) => active ? match ? "met" : "mismatch" : ""
  const facts = [
    {key:"category", label:t("category"), value:t(product.category), tag:status(c.category,c.category===product.category)},
    {key:"audience", label:proofText("use"), value:t(product.audience), tag:status(c.audience,c.audience===product.audience)},
    {key:"platform", label:proofText("platforms"), value:product.platforms.join(", ") || proofText("unlisted"),
      tag:c.platform ? platformMet ? "met" : "confirm" : "", note:c.platform && !platformMet ? proofText("unconfirmed",{value:missing.join(", ")}) : ""},
    {key:"price", label:proofText("fromPrice"), value:formatPrice(product)}
  ]
  const pricing = facts[3]
  if (c.budget !== null || c.floor !== null || c.known) {
    pricing.tag = price == null ? "confirm" : c.budget !== null && price > c.budget || c.floor !== null && price < c.floor ? "mismatch" : "met"
    if (price != null && c.budget !== null) pricing.note = price <= c.budget ? proofText("within") : proofText("above",{value:money(price-c.budget)})
  }
  if (c.text) facts.push({key:"text",label:proofText("words"),value:c.text,tag:status(true,textMet),note:proofText(textMet ? "textMatch" : "textMiss")})
  return facts
}

function evidenceCell(fact) {
  if (fact.tag === "met" && !fact.note) {
    return '<td><span class="proof-confirmed" data-state="met">'+icon("tick")+'<span>'+clean(fact.value)+'</span><span class="sr">'+clean(proofText("met"))+'</span></span></td>'
  }
  const glyph = fact.tag === "met" ? "tick" : "info"
  const badge = fact.tag ? '<small class="proof-note" data-state="'+fact.tag+'">'+icon(glyph)+'<span>'+clean(fact.note || proofText(fact.tag))+'</span></small>' : ""
  return '<td>'+clean(fact.value)+badge+'</td>'
}

function proofProductHeader(p) {
  return '<th scope="col" class="proof-product"><span class="proof-art"><img alt="" width="80" height="80" src="'+clean(p.image)+'"></span><small>'+clean(localName(p,"vendor"))+'</small><strong>'+clean(localName(p,"name"))+'</strong></th>'
}

function proofSource(p) {
  return '<td><a data-partner-link class="proof-source" href="'+clean(p.url)+'" target="_blank" rel="noopener" aria-label="'+clean(t("source")+", "+localName(p,"name"))+'">'+clean(proofText("sourceLink"))+icon("outside")+'</a></td>'
}

function proofTable(items) {
  const evidence = items.map(evidenceFor)
  const facts = evidence[0].map((fact,i) =>
    '<tr><th scope="row">'+clean(fact.label)+'</th>'+evidence.map(row => evidenceCell(row[i])).join("")+'</tr>')
  if (items.some(p => p.sku)) facts.push('<tr><th scope="row">'+clean(proofText("sku"))+'</th>'+items.map(p => '<td>'+clean(p.sku || proofText("sourceMissing"))+'</td>').join("")+'</tr>')
  return '<table class="proof-table" aria-labelledby="proof-title"><thead><tr><td></td>'+items.map(proofProductHeader).join("")+'</tr></thead><tbody>'+
    facts.join("")+'<tr><th scope="row">'+clean(proofText("source"))+'</th>'+items.map(proofSource).join("")+'</tr></tbody></table>'
}

function renderProof() {
  const selected = proofProduct(proofSubject)
  if (!selected) return
  const peer = proofProduct(proofPeer)
  const options = products.filter(p => p.id !== selected.id && (!savedOnly || saved.has(p.id)))
  const request = chipsFor(conditions).map(([,label]) => label).join(", ")
  const choices = proofCandidates(selected)
  const title = proofText(peer ? "comparison" : "title")
  proofDialog.setAttribute("aria-labelledby","proof-title")
  proofDialog.innerHTML = '<div class="proof-head"><h2 id="proof-title" tabindex="-1">'+clean(title)+'</h2><button type="button" data-proof-close class="tool" aria-label="'+clean(t("close"))+'">'+icon("close")+'</button></div>'+
    (request ? '<p class="proof-query"><span>'+clean(proofText("request"))+'</span> '+clean(request)+'</p>' : "")+
    (options.length ? '<div class="proof-compare"><label for="proof-peer-trigger">'+clean(proofText("compare"))+'</label><needle-select class="picker"><select aria-label="'+clean(proofText("compare"))+'" id="proof-peer"><option value="">'+clean(proofText("single"))+'</option>'+
      options.map(p => '<option data-image="'+clean(p.image)+'" data-publisher="'+clean(localName(p,"vendor"))+'" value="'+clean(p.id)+'"'+(p.id===proofPeer ? " selected" : "")+'>'+clean(localName(p,"name"))+'</option>').join("")+'</select></needle-select></div>' : "")+
    proofTable(peer ? [selected,peer] : [selected])+
    (choices.length ? '<section class="proof-change"><h3>'+clean(proofText("recoveryTitle"))+'</h3><div class="proof-actions">'+choices.map(choice => proofAction(choice,selected.id)).join("")+'</div></section>' : "")
}

function openProof(id, trigger, event) {
  if (!proofProduct(id) || !proofDialog) return
  const {exact,alternatives} = partitionFor(conditions)
  proofSubject = id
  proofPeer = alternatives.some(p => p.id===id) && exact.length ? exact[0].id : ""
  proofOpener = trigger || document.activeElement
  proofReturnScope = proofOpener?.closest(".product-card") ? ".product-card " : proofOpener?.closest("#inspection") ? "#inspection " : ""
  renderProof()
  showCatalogueLayer(proofDialog,event)
  proofDialog.scrollTop = 0
  document.getElementById("proof-title").focus({preventScroll:true})
}

function proofReconfigured() {
  if (!proofDialog?.open) return
  const ownedFocus = document.hasFocus()
  const previous = document.activeElement
  const focusKey = previous.id || (previous.hasAttribute("data-proof-close") ? "[data-proof-close]" : "")
  const key = previous.dataset.proofChange
  renderProof()
  const next = key ? proofDialog.querySelector('[data-proof-change="'+CSS.escape(key)+'"]') :
    focusKey.startsWith("[") ? proofDialog.querySelector(focusKey) : document.getElementById(focusKey)
  const active = next || document.getElementById("proof-title")
  if (ownedFocus) active.focus({preventScroll:true})
}

proofDialog?.addEventListener("close",() => {
  if (proofDialog.open) return
  const selector = '[data-proof-open="'+CSS.escape(proofSubject)+'"]'
  const trigger = proofOpener?.isConnected ? proofOpener : document.querySelector(proofReturnScope+selector) || document.querySelector(selector)
  const active = trigger || document.getElementById("query-input")
  active?.focus({preventScroll:true})
  proofOpener = null
})
proofDialog?.addEventListener("change",event => {
  if (event.target.id !== "proof-peer") return
  proofPeer = event.target.value
  renderProof()
  if (proofPeer && pointerFeedback(event)) proofDialog.querySelector(".proof-table").setAttribute("data-peer-change","")
  document.getElementById("proof-peer").parentElement.focus({preventScroll:true})
})
function applyProofRecovery(next,event) {
  const modal = proofDialog.open
  if (modal) closeCatalogueLayer(proofDialog,event)
  applyDiscoveryConditions(next,event)
  if (!modal) {
    const heading = document.getElementById("result-title")
    heading.tabIndex = -1
    heading.focus({preventScroll:true})
  }
}

document.addEventListener("click", event => {
  const button = event.target.closest("button")
  if (!button) return
  if (button.dataset.proofOpen) return openProof(button.dataset.proofOpen,button,event)
  if (button.hasAttribute("data-proof-close")) return closeCatalogueLayer(proofDialog,event)
  if (button.dataset.proofExample) return applyProofRecovery(parseQuery(button.dataset.proofExample),event)
  if (!button.dataset.proofChange) return
  const item = proofProduct(button.dataset.proofTarget)
  const choice = proofCandidates(item).find(option => option.key === button.dataset.proofChange)
  if (!choice) return
  applyProofRecovery(choice.next,event)
})
