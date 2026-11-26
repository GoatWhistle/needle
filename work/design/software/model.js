const catalog = JSON.parse(document.querySelector("#data").textContent)
const param = new URLSearchParams(location.search)
let locale = param.get("locale") === "en" ? "en" : "ru"
let theme = param.get("theme") === "dark" ? "dark" : "light"
const t = key => catalog[locale][key]
const products = catalog.products
const blank = () => ({category:"", audience:"", platform:"", budget:null, known:false, text:""})
const $ = selector => document.querySelector(selector)
const normalize = value => String(value).normalize("NFKC").toLowerCase().replaceAll("ё","е")
const tokensOf = value => normalize(value).match(/[\p{L}\d]+/gu) || []
const words = key => [...catalog.ru.words[key], ...catalog.en.words[key]].map(normalize)
const platforms = [...new Set(products.flatMap(p => p.platforms))]
const platformNames = new Map(platforms.flatMap(platform => [
  platform, ...(catalog.ru.words.platformAliases[platform] || []), ...(catalog.en.words.platformAliases[platform] || [])
].map(alias => [normalize(alias), platform])))
const numberTerm = String.raw`(\d+(?:[ .,]\d{3})*(?:[.,]\d{1,2})?)`
const multiplierTerm = "(?:" + words("thousands").join("|") + ")"
const budgetPattern = new RegExp(
  "(?:^|\\s)(?:" + words("limits").join("|") + ")\\s*₽?\\s*" + numberTerm +
  "(?:\\s*(" + multiplierTerm + ")\\.?(?![\\p{L}]))?", "u")
const publicPricePhrases = words("publicPrice").sort((a,b) => b.length - a.length)
let query = t("defaultQuery")
let conditions = parseQuery(query)
let sort = "match"
let savedOnly = false
let beforeSaved = null
let viewed = ""
let chosenSuggestion = -1
let suggestions = []
let opener
let draft = null
const saved = new Set(readSaved())
function readSaved() {
  try {
    const ids = JSON.parse(localStorage.getItem("needle.software.saved") || "[]")
    return Array.isArray(ids) ? ids.filter(id => products.some(p => p.id === id)) : []
  } catch { return [] }
}
function writeSaved() {
  try { localStorage.setItem("needle.software.saved", JSON.stringify([...saved])) } catch {}
}
const localName = (p, field) => p[field][locale] || p[field].ru
const clean = value => String(value).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;")
const money = value => new Intl.NumberFormat(locale === "ru" ? "ru-RU" : "en-GB", { style:"currency", currency:"RUB", minimumFractionDigits:0, maximumFractionDigits:2 }).format(value)
function productText(p) {
  return tokensOf([p.name.ru,p.name.en,p.vendor.ru,p.vendor.en].join(" "))
}
function parseQuery(raw) {
  const parsed = blank()
  const exact = products.find(p => [p.name.ru,p.name.en].some(name => normalize(name) === normalize(raw.trim())))
  if(exact) { parsed.text = raw.trim(); return parsed }
  let text = normalize(raw).replace(/up\s+to/g,"upto")
  const price = text.match(budgetPattern)
  if(price) {
    const amount = Number(price[1].replace(/[ .,](?=\d{3}(?!\d))/g,"").replace(",","."))
    if(Number.isFinite(amount)) parsed.budget = amount * (price[2] ? 1000 : 1)
    text = text.replace(price[0]," ")
  }
  const publicPrice = publicPricePhrases.find(phrase => text.includes(phrase))
  if(publicPrice) {
    parsed.known = true
    text = text.replace(publicPrice," ")
  }
  const leftovers = []
  for(const term of tokensOf(text)) {
    if(words("office").includes(term)) parsed.category = "office"
    else if(words("security").includes(term)) parsed.category = "security"
    else if(words("business").includes(term)) parsed.audience = "business"
    else if(words("home").includes(term)) parsed.audience = "home"
    else if(platformNames.has(term)) parsed.platform = platformNames.get(term)
    else if(!words("stop").includes(term)) leftovers.push(term)
  }
  parsed.text = leftovers.join(" ")
  return parsed
}
function descriptions(p, criteria = conditions) {
  const reasons = []
  if(criteria.platform && !p.platforms.includes(criteria.platform)) reasons.push(t("unknownPlatform").replace("{value}",criteria.platform))
  if(criteria.budget !== null) {
    if(p.priceFrom == null) reasons.push(t("noAmount"))
    else if(p.priceFrom > criteria.budget) reasons.push(t("overBudget"))
  } else if(criteria.known && p.priceFrom == null) reasons.push(t("noPublic"))
  return reasons
}
function partition(criteria = conditions, onlySaved = savedOnly) {
  const relevant = products.filter(p => {
    if(onlySaved && !saved.has(p.id)) return false
    if(criteria.category && p.category !== criteria.category || criteria.audience && p.audience !== criteria.audience) return false
    const terms = tokensOf(criteria.text)
    const searchable = productText(p)
    return terms.every(term => searchable.some(token => token.startsWith(term)))
  })
  const position = (a,b) => {
    if(sort === "price") return (a.priceFrom ?? Infinity) - (b.priceFrom ?? Infinity) || localName(a,"name").localeCompare(localName(b,"name"),locale)
    if(sort === "name") return localName(a,"name").localeCompare(localName(b,"name"),locale)
    return 0
  }
  return {
    exact: relevant.filter(p => !descriptions(p, criteria).length).sort(position),
    alternatives: relevant.filter(p => descriptions(p, criteria).length).sort((a,b) => descriptions(a, criteria).length - descriptions(b, criteria).length || position(a,b))
  }
}
function chipsFor(c) {
  return [["category",c.category && t(c.category)], ["audience",c.audience && t(c.audience)], ["platform",c.platform], ["budget",c.budget !== null && t("limit")+" "+money(c.budget)], ["known",c.known && t("known")], ["text",c.text]].filter(([,label]) => Boolean(label))
}
const partitionFor = criteria => partition(criteria)
const chips = () => chipsFor(conditions)
function describeQuery(value) {
  const phrasing = t("queryPhrases")
  const parts = []
  if (value.category) parts.push(t("assist")[value.category+"Query"])
  if (value.audience) parts.push(phrasing[value.audience])
  if (value.platform) parts.push(phrasing.platform.replace("{value}",value.platform))
  if (value.budget !== null) {
    const amount = new Intl.NumberFormat(locale,{maximumFractionDigits:2}).format(value.budget)
    parts.push(phrasing.budget.replace("{value}",amount))
  }
  if (value.known) parts.push(phrasing.known)
  if (value.text) parts.push(value.text)
  const phrase = parts.join(" ")
  return phrase.charAt(0).toLocaleUpperCase(locale) + phrase.slice(1)
}
function setConditions(value) {
  conditions = value
  query = describeQuery(value)
}
