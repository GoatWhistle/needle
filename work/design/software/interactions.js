let transfer
let composing = false
function updateCopy() {
  document.documentElement.lang = locale
  document.documentElement.dataset.theme = theme
  document.title = t("title")+" | Needle"
  for(const el of document.querySelectorAll("[data-copy]")) el.textContent = t(el.dataset.copy)
  for(const el of document.querySelectorAll("[data-label]")) el.setAttribute("aria-label",t(el.dataset.label))
  for(const el of document.querySelectorAll("[data-placeholder]")) el.placeholder = t(el.dataset.placeholder)
  for(const el of document.querySelectorAll("[data-icon]")) el.innerHTML = icon(el.dataset.icon)
  $("#sort").innerHTML = ["match","price","name"].map(key=>`<option value="${key}">${clean(t(key))}</option>`).join("")
  $("#sort").value = sort
}
function syncSearchInput() {
  $("#query-input").value = query
  $("#clear-query").hidden = !query
}
function redraw(event, options) {
  closeSuggestions()
  syncSearchInput()
  withResultMotion(() => {
    renderFilters()
    renderDiscoveryTools()
    renderResults()
  },event,options)
}
function applyDiscoveryConditions(next,event) {
  const removed = chips().filter(([key]) => conditions[key] !== blank()[key] && next[key] === blank()[key])
  undoEntry = removed.length===1 ? {query, conditions:{...conditions},literal:literalQuery, correction:lastCorrection,label:removed[0][1]} : null
  literalQuery = false
  lastCorrection = null
  setConditions(next)
  inspectionFacet = ""
  redraw(event,{chips:true})
  publishSearch()
}
function selectQuery(value,event,allowCorrection=true) {
  if (allowCorrection && value.trim() === query) { redraw(event); publishSearch(); return }
  query = value.trim().slice(0,400)
  const result = interpretQuery(query,allowCorrection)
  conditions = result.conditions
  lastCorrection = result.correction
  literalQuery = !allowCorrection
  undoEntry = null
  inspectionFacet = ""
  redraw(event,{chips:true})
  publishSearch()
}
function focusPart(selector) {
  const el = $(selector)
  ;(el?.closest("needle-select") || el)?.focus({preventScroll:true})
}
function changeFilter(key,control,object) {
  if(key==="known") return {...object,known:control.checked}
  if(key==="budget") return {...object,budget:control.value!=="" && Number.isFinite(control.valueAsNumber) ? Math.max(0,control.valueAsNumber) : null}
  return {...object,[key]:control.value}
}
function transitionArt(from, update, to, event) {
  if(transfer) {
    transfer.animation.skipTransition()
    transfer.apply()
    transfer.clear()
  }
  if(!from || !event?.detail || !document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) { update(); return }
  let applied=false, dest
  function apply() {
    if(applied) return
    applied=true
    from.removeAttribute("data-moving")
    update()
    dest=to()
    dest?.setAttribute("data-moving","")
  }
  function clear() {
    if(transfer?.apply!==apply) return
    dest?.removeAttribute("data-moving")
    from.removeAttribute("data-moving")
    delete document.documentElement.dataset.transfer
    transfer=null
  }
  from.setAttribute("data-moving","")
  document.documentElement.dataset.transfer=""
  const animation=document.startViewTransition(apply)
  transfer={animation,apply,clear}
  animation.finished.then(clear,clear)
}
function closeDialog(dialog,event) {
  if(dialog.id==="product-details") {
    const id=viewed
    transitionArt(dialog.querySelector(".licence-sheet"),()=>closeCatalogueLayer(dialog,event),()=>document.querySelector(`[data-id="${CSS.escape(id)}"] .licence-sheet`),event)
  } else closeCatalogueLayer(dialog,event)
}
document.addEventListener("submit",event=>{
  event.preventDefault()
  if(event.target.id==="query-form") {
    if(!composing) selectQuery($("#query-input").value,event)
  } else if(event.target.id==="mobile-filters") {
    closeCatalogueLayer($("#filter-dialog"),event)
    applyDiscoveryConditions(draft,event)
  }
})
document.addEventListener("change",event=>{
  const control=event.target
  if(control.id==="sort"){sort=control.value;withResultMotion(renderResults,event);publishSearch();return}
  if(control.id==="inspection-facet"){inspectionFacet=control.value;const {exact,alternatives}=partition();renderInspection(exact,alternatives);focusPart("#inspection-facet");return}
  const {key}=control.dataset
  if(!key) return
  if(control.closest("#filter-dialog")) { draft=changeFilter(key,control,draft);return }
  if(!control.closest("#filter-form"))return
  const val=control.value
  applyDiscoveryConditions(changeFilter(key,control,conditions),event)
  const next = [...$("#sidebar").querySelectorAll("[data-key]")].find(el=>el.dataset.key===key && (el.type!=="radio" || el.value===val))
  ;(next?.closest("needle-select") || next)?.focus({preventScroll:true})
})
document.addEventListener("click",event=>{
  const el=event.target.closest("button, [data-suggestion]")
  if(!el || !el.closest(".search-area"))closeSuggestions()
  if(!el)return
  if(el.id==="back-to-results"){closeSuggestions();syncSearchInput();focusPart("#query-input");if(matchMedia("(pointer:coarse)").matches)$("#query-input").blur();return}
  if(el.id==="share-query"){copySelection(event);return}
  if(el.hasAttribute("data-suggestion")) {pickSuggestion(Number(el.dataset.suggestion),event);return}
  if(el.id==="clear-query"){selectQuery("",event);focusPart("#query-input");showSuggestions(true);return}
  if(el.id==="inspection-toggle"){toggleInspection(event);return}
  if(el.hasAttribute("data-sample")){
    savedOnly=false
    beforeSaved=null
    selectQuery(t("examples")[Number(el.dataset.sample)],event)
    const heading=$("#result-title")
    heading.focus({preventScroll:true})
    const top=matchMedia("(max-width:47.99rem)").matches ? $(".query-rail").getBoundingClientRect().height : 0
    if(heading.getBoundingClientRect().top<top) heading.scrollIntoView({block:"start"})
    return
  }
  if(el.hasAttribute("data-original")){selectQuery(lastCorrection.original,event,false);focusPart("#query-input");return}
  if(el.hasAttribute("data-undo") && undoEntry){
    query=undoEntry.query;conditions=undoEntry.conditions;literalQuery=undoEntry.literal;lastCorrection=undoEntry.correction
    undoEntry=null;inspectionFacet="";redraw(event,{chips:true});publishSearch();focusPart("#conditions button, #query-input");return
  }
  if(el.dataset.remove) { const key=el.dataset.remove;applyDiscoveryConditions({...conditions,[key]:blank()[key]},event);focusPart("#conditions button, #query-input");return }
  if(el.hasAttribute("data-reset") || el.hasAttribute("data-browse")) {if(el.hasAttribute("data-browse"))savedOnly=false;applyDiscoveryConditions(blank(),event);focusPart("#query-input");return}
  if(el.hasAttribute("data-reset-draft")){draft=blank();renderFilterDialog();focusPart("#filter-dialog [data-reset-draft]");return}
  if(el.dataset.save) {toggleSaved(el,event);return}
  if(el.id==="saved"){
    if(!savedOnly){beforeSaved={conditions:{...conditions},query,literal:literalQuery,correction:lastCorrection};setConditions(blank());lastCorrection=null;literalQuery=false}
    else if(beforeSaved){conditions=beforeSaved.conditions;query=beforeSaved.query;literalQuery=beforeSaved.literal;lastCorrection=beforeSaved.correction;beforeSaved=null}
    savedOnly=!savedOnly;undoEntry=null;redraw(event,{chips:true});return
  }
  if(el.id==="show-filters"){draft={...conditions};opener=el;renderFilterDialog();showCatalogueLayer($("#filter-dialog"),event);return}
  if(el.dataset.detail){
    const p=products.find(p=>p.id===el.dataset.detail)
    if(!p || $("#product-details").open)return
    const origin=el.closest(".product-card").querySelector(".licence-sheet")
    opener=el
    transitionArt(origin,()=>{viewed=p.id;renderDetail(p);showCatalogueLayer($("#product-details"),event);focusPart("#detail-title")},()=>$("#product-details .licence-sheet"),event)
    return
  }
  if(el.hasAttribute("data-close"))closeDialog(el.closest("dialog"),event)
})
for(const dialog of document.querySelectorAll("#product-details, #filter-dialog")){
  dialog.addEventListener("close",()=>{if(dialog.open)return;if(dialog.id==="product-details")viewed="";opener?.focus({preventScroll:true})})
  dialog.addEventListener("cancel",()=>{transfer?.animation.skipTransition()})
}
const input=$("#query-input")
input.addEventListener("input",()=>{$("#clear-query").hidden=!input.value;if(!composing)showSuggestions()})
input.addEventListener("compositionstart",()=>{composing=true})
input.addEventListener("compositionend",()=>{composing=false;showSuggestions()})
input.addEventListener("keydown",event=>{
  if(composing)return
  if(event.key==="Escape"){if(!$("#suggestions").hidden){event.preventDefault();closeSuggestions()}return}
  if(["ArrowDown","ArrowUp"].includes(event.key)){
    if($("#suggestions").hidden)showSuggestions(true)
    if(!suggestions.length)return
    event.preventDefault()
    moveSuggestion(event.key==="ArrowDown"?1:-1)
  }else if(event.key==="Enter" && chosenSuggestion>=0){event.preventDefault();pickSuggestion(chosenSuggestion,event)}
})
$(".search-area").addEventListener("focusout",event=>{if(!event.currentTarget.contains(event.relatedTarget))closeSuggestions()})
$("#suggestions").addEventListener("pointerdown",event=>event.preventDefault())
window.addEventListener("message",event=>{
  if(event.origin!==location.origin || event.source!==parent)return
  if(event.data?.type==="needle:restore" && typeof event.data.search==="string"){restoreSearch(event.data.search);return}
  if(event.data?.type!=="needle:configure")return
  const next=event.data
  if(["light","dark"].includes(next.theme))theme=next.theme
  document.documentElement.dataset.theme=theme
  if(!["ru","en"].includes(next.locale)||next.locale===locale)return
  const entry=input.value
  const typing=entry!==query
  const wasDefault=query===t("defaultQuery")
  const canonical=query===describeQuery(conditions)
  locale=next.locale
  if(wasDefault)query=t("defaultQuery")
  else if(canonical)query=describeQuery(conditions)
  updateCopy();redraw()
  proofReconfigured()
  if(typing) {input.value=entry; $("#clear-query").hidden=!entry}
  if(viewed)renderDetail(products.find(p=>p.id===viewed))
  if($("#filter-dialog").open)renderFilterDialog()
})
window.addEventListener("popstate",()=>restoreSearch(location.search))
updateCopy()
restoreSearch(location.search)
document.documentElement.setAttribute("data-catalogue-ready","")
if (parent !== window) parent.postMessage({type:"needle:ready"}, location.origin)
