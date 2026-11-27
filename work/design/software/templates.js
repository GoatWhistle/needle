const paths = {
  chevron:'<path d="m6 9 6 6 6-6"/>',
  share:'<path d="m9 15 6-6m-4-1 2-2a4.2 4.2 0 0 1 6 6l-2 2m-4 2-2 2a4.2 4.2 0 0 1-6-6l2-2"/>',
  back:'<path d="M20 12H4m7-7-7 7 7 7"/>',
  search:'<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 4.3 4.3"/>',
  close:'<path d="m6 6 12 12M18 6 6 18"/>',
  right:'<path d="M4 12h15m-6-6 6 6-6 6"/>',
  outside:'<path d="M6 18 18 6M7 6h11v11"/>',
  heart:'<path d="m12 20-8.4-8.5a4.9 4.9 0 0 1 7-7l1.4 1.4 1.4-1.4a4.9 4.9 0 0 1 7 7Z"/>',
  filters:'<path d="M3 7h9m5 0h4M3 17h3m5 0h10"/><circle cx="14.5" cy="7" r="2.5"/><circle cx="8.5" cy="17" r="2.5"/>',
  sort:'<path d="M8 4v15m-4-4 4 4 4-4m4 5V5m-4 4 4-4 4 4"/>',
  layers:'<path d="m3 8 9-5 9 5-9 5-9-5Zm0 5 9 5 9-5M3 17l9 5 9-5"/>',
  tick:'<path d="m5 12 4 4L19 6"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v1"/>',
}
const icon = name => '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'+paths[name]+'</svg>'
const count = n => '<span class="number">'+n+'</span>'
function formatPrice(p) {
  return p.priceFrom == null ? t("quote") : t("from")+" "+money(p.priceFrom)
}
function outbound(p) {
  const text = t(p.priceFrom == null ? "request" : "choose")
  return `<a class="purchase" data-partner-link href="${clean(p.url)}" target="_blank" rel="noopener" aria-label="${clean(text+" · "+localName(p,"name")+" · Softline Store")}">${text}${icon("outside")}</a>`
}
function card(p, alternative) {
  const name = clean(localName(p,"name"))
  const kept = saved.has(p.id)
  const reason = alternative ? descriptions(p) : []
  return `<article class="product-card" data-id="${clean(p.id)}">
    <div class="art">
      <button class="art-link" type="button" data-detail="${clean(p.id)}" aria-label="${clean(t("details")+" · "+localName(p,"name"))}" tabindex="-1">
        <span class="licence-sheet"><img src="${clean(p.image)}" alt="" width="128" height="128" loading="lazy"></span>
      </button>
      <button class="tool heart" type="button" data-save="${clean(p.id)}" aria-pressed="${kept}" aria-label="${clean(savedLabel(p,kept))}">${icon("heart")}</button>
    </div>
    <div class="card-copy"><p class="vendor">${clean(localName(p,"vendor"))}</p>
      <h3><button type="button" data-detail="${clean(p.id)}">${name}</button></h3>
      <p class="facts"><span ${conditions.audience===p.audience?'data-match="audience"':""}>${clean(t(p.audience))}</span> <span aria-hidden="true">/</span> ${p.platforms.map(os=>'<span'+(os===conditions.platform?' data-match="platform"':"")+'>'+clean(os)+'</span>').join(", ")}</p>
      ${reason.length?`<p class="reason">${icon("info")}<span>${clean(reason.join(". "))}</span></p>`:""}
    </div><div class="buy">${proofButton(p)}<p class="price" ${p.priceFrom!==null && (conditions.known || conditions.budget!==null && p.priceFrom<=conditions.budget)?'data-match="price"':""}>${clean(formatPrice(p))}</p>${outbound(p)}</div>
  </article>`
}
function filterFields(c, scope) {
  const radios = (key, values, caption, label) => `<fieldset><legend>${t(caption)}</legend>
    ${values.map(value=>`<label class="filter-row"><input type="radio" data-key="${key}" name="${scope}-${key}" value="${clean(value)}" ${value===c[key]?"checked":""}><span>${clean(value ? label(value) : t("any"))}</span>${key==="category" ? '<small>'+products.filter(p => !value || p.category === value).length+'</small>':""}</label>`).join("")}</fieldset>`
  return radios("category",["","office","security"],"category",t) + radios("audience",["","business","home"],"audience",t) +
    `<fieldset><legend>${t("platform")}</legend><needle-select class="picker"><select data-key="platform" aria-label="${t("platform")}">${["",...platforms,...(platformList(c.platform).length > 1 ? [c.platform] : [])].map(os=>`<option value="${clean(os)}" ${os===c.platform?"selected":""}>${clean(os||t("any"))}</option>`).join("")}</select></needle-select></fieldset>
    <fieldset><legend>${t("pricing")}</legend><label class="filter-row"><input data-key="known" type="checkbox" ${c.known?"checked":""}><span>${t("known")}</span></label>
    <label class="budget-field"><span>${t("limit")} ₽</span><input type="number" min="0" step="any" inputmode="decimal" data-key="budget" aria-label="${t("limit")} ₽" value="${c.budget??""}"></label></fieldset>`
}
function renderFilters() {
  const form = $("#filter-form")
  if (form?.dataset.locale === locale) {
    for (const field of form.querySelectorAll("[data-key]")) {
      const value = conditions[field.dataset.key]
      if (field.type === "checkbox") field.checked = value
      else if (field.type === "radio") field.checked = field.value === value
      else if (field.value !== String(value ?? "")) {
        field.value = value ?? ""
        field.closest("needle-select")?.refresh()
      }
    }
    return
  }
  $("#sidebar").innerHTML = '<div class="aside-head"><h2>'+t("filters")+'</h2><button class="link" type="button" data-reset>'+t("reset")+'</button></div>'+
    '<form id="filter-form" data-locale="'+locale+'">'+filterFields(conditions,"aside")+'</form>'
}
function renderResults() {
  const { exact, alternatives } = partition()
  const active = chips()
  const heading = savedOnly ? t("saved") : active.length ? t("exact") : t("all")
  $("#result-title").innerHTML = clean(heading)+" "+count(exact.length)
  $("#alternative-title").innerHTML = t("alternatives")+" "+count(alternatives.length)
  $("#counts").textContent = heading+" "+exact.length+". "+t("alternatives")+" "+alternatives.length
  $(".listing").dataset.split = String(exact.length>0 && exact.length<=2 && alternatives.length===1)
  $("#exact-results").innerHTML = exact.length ? exact.map(p=>card(p,false)).join("") : recoveryMarkup()
  $("#alternative-results").innerHTML = alternatives.map(p=>card(p,true)).join("")
  $("#alternatives").hidden = !alternatives.length
  $("#conditions").innerHTML = active.map(([key,label])=>`<button class="condition-chip" type="button" data-remove="${clean(key)}" aria-label="${clean(t("remove")+" · "+label)}">${clean(label)}${icon("close")}</button>`).join("")
  $("#conditions").parentElement.dataset.empty = String(!active.length)
  $("#saved").setAttribute("aria-pressed",String(savedOnly))
  updateSavedCount()
  $("#share-query").hidden = savedOnly
  $("#share-query").title = t("share")
  resetShareFeedback()
  renderInspection(exact, alternatives)
}
function renderDetail(p) {
  const name=clean(localName(p,"name"))
  const rows=[[t("vendor"),localName(p,"vendor")],[t("category"),t(p.category)],[t("audience"),t(p.audience)],[t("platform"),p.platforms.join(", ") || t("unknownOs")]]
  const reasons=descriptions(p)
  $("#product-details").innerHTML = `<div class="dialog-top"><span>${t("software")}</span><button type="button" data-close class="tool" aria-label="${t("close")}">${icon("close")}</button></div>
    <div class="detail-main"><div class="detail-art"><span class="licence-sheet"><img src="${clean(p.image)}" alt="" width="192" height="192"></span></div><div>
    <p class="vendor">${clean(localName(p,"vendor"))}</p><h2 id="detail-title" tabindex="-1">${name}</h2>
    <dl>${rows.map(([k,v])=>`<div><dt>${clean(k)}</dt><dd>${clean(v)}</dd></div>`).join("")}</dl></div></div>
    ${reasons.length?`<div class="detail-reasons"><h3>${t("reason")}</h3><p>${clean(reasons.join(". "))}</p></div>`:""}
    <div class="detail-buy"><strong>${clean(formatPrice(p))}</strong>${outbound(p)}</div><p class="dialog-note">${t("linkNote")}</p>`
}
function renderFilterDialog() {
  $("#filter-dialog").innerHTML = `<div class="dialog-top"><h2 id="filters-title">${t("filters")}</h2><button type="button" data-close class="tool" aria-label="${t("close")}">${icon("close")}</button></div>
   <form id="mobile-filters">${filterFields(draft,"modal")}<div class="filter-actions"><button class="link" data-reset-draft type="button">${t("reset")}</button><button class="purchase" type="submit">${t("apply")}</button></div></form>`
}
