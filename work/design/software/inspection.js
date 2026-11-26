let inspectionFacet = ""
let inspectionExpanded = false

function renderInspection(exact, alternatives) {
  const all = [...exact, ...alternatives]
  const active = chips()
  const facetKeys = ["budget","platform","known","audience","category","text"]
  const facets = facetKeys.filter(key => active.some(([name]) => name === key))
  if (!facets.length) facets.push("price","platforms")
  if (!facets.includes(inspectionFacet)) inspectionFacet = facets[0]
  const label = key => active.find(([name]) => name === key)?.[1] || t(key === "price" ? "pricing" : "platform")
  const caption = t("compareCount").replace("{shown}", Math.min(3, all.length)).replace("{total}", all.length)
  const lines = all.slice(0,3).map(p => {
    const factKey = {budget:"price",known:"price",platforms:"platform"}[inspectionFacet] || inspectionFacet
    const fact = evidenceFor(p).find(row => row.key === factKey)
    const value = inspectionFacet === "platform" ? fact.tag === "met" ? conditions.platform : t("verifyValue") :
      factKey === "price" ? p.priceFrom === null ? t("quote") : money(p.priceFrom) : fact.value
    const name = localName(p,"name")
    const state = fact.tag || "neutral"
    return '<li><button type="button" data-proof-open="'+clean(p.id)+'" aria-haspopup="dialog" aria-label="'+clean(name+" · "+label(inspectionFacet)+" · "+value+" · "+t("inspectProduct"))+'"><span class="inspection-name">'+clean(name)+'</span><span class="inspection-value" data-state="'+state+'">'+clean(value)+(state==="neutral"?icon("right"):icon(state==="met"?"tick":"info"))+'</span></button></li>'
  })
  const select = '<needle-select class="picker inspection-facet"><select aria-label="'+clean(t("checkFacet"))+'" id="inspection-facet">'+facets.map(key=>'<option value="'+key+'"'+(key===inspectionFacet?" selected":"")+'>'+clean(label(key))+'</option>').join("")+'</select></needle-select>'
  const content = all.length ? '<div class="inspection-legend"><span>'+clean(t("product"))+'</span>'+select+'</div><ul>'+lines.join("")+'</ul>'+(all.length>3?'<small>'+clean(caption)+'</small>':"") : '<p class="inspection-empty">'+clean(t("nothingToCheck"))+'</p>'
  $("#inspection-body").innerHTML = '<div class="inspection-clip"><div class="inspection-content">'+content+'</div></div>'
  const toggle = $("#inspection-toggle")
  toggle.innerHTML = '<span>'+clean(t("inspection"))+'</span>'+icon("chevron")
  syncInspection()
}

function toggleInspection(event) {
  inspectionExpanded = !inspectionExpanded
  syncInspection(event)
}

function syncInspection(event) {
  const toggle = $("#inspection-toggle")
  const body = $("#inspection-body")
  body.inert = !inspectionExpanded
  body.setAttribute("aria-hidden", String(!inspectionExpanded))
  toggle.setAttribute("aria-label", t(inspectionExpanded ? "lessProof" : "moreProof"))
  toggle.setAttribute("aria-expanded", String(inspectionExpanded))
  $("#inspection").toggleAttribute("data-rolling", pointerFeedback(event))
  $("#inspection").dataset.expanded = String(inspectionExpanded)
}

function renderDiscoveryTools() {
  $("#sample-searches").innerHTML = '<span>'+clean(t("try"))+'</span>'+t("examples").map((raw,i) =>
    '<button type="button" data-sample="'+i+'"'+(JSON.stringify(parseQuery(raw))===JSON.stringify(conditions)?' aria-current="true"':"")+'>'+clean(t("sampleNames")[i])+'</button>').join("")
  const notice = $("#query-notice")
  if (lastCorrection) {
    notice.innerHTML = '<span>'+clean(t("assist").correction)+" <strong>"+clean(lastCorrection.corrected)+"</strong>"+'</span><button type="button" data-original>'+clean(t("assist").original)+'</button>'
  } else if (undoEntry) {
    notice.innerHTML = '<span>'+clean(t("removedCondition").replace("{value}",undoEntry.label))+'</span><button type="button" data-undo>'+clean(t("undo"))+'</button>'
  } else notice.replaceChildren()
}
