const catalog = JSON.parse(document.querySelector("#data").textContent)
const param = new URLSearchParams(location.search)
let locale = param.get("locale") === "en" ? "en" : "ru"
let theme = param.get("theme") === "dark" ? "dark" : "light"
const t = key => catalog[locale][key]
const products = catalog.products
const blank = () => ({category:"", audience:"", platform:"", budget:null, floor:null, known:false, cheap:false, text:""})
const anyPlatformSeparator = " / "
const platformList = value => value ? value.split(/, | \/ /) : []
const missingPlatforms = (p, value) => {
  const wanted = platformList(value)
  const missing = wanted.filter(platform => !p.platforms.includes(platform))
  return value.includes(anyPlatformSeparator) && missing.length < wanted.length ? [] : missing
}
const $ = selector => document.querySelector(selector)
const normalize = value => String(value).normalize("NFKC").toLowerCase().replaceAll("ё","е")
const tokensOf = value => normalize(value).match(/[\p{L}\d]+/gu) || []
const words = key => [...catalog.ru.words[key], ...catalog.en.words[key]].map(normalize)
const platforms = [...new Set(products.flatMap(p => p.platforms))]
const knownPlatforms = [...new Set([...platforms, ...Object.keys(catalog.ru.words.platformAliases), ...Object.keys(catalog.en.words.platformAliases)])]
const platformNames = new Map(knownPlatforms.flatMap(platform => [
  platform, ...(catalog.ru.words.platformAliases[platform] || []), ...(catalog.en.words.platformAliases[platform] || [])
].map(alias => [normalize(alias), platform])))
const escapePattern = value => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
const numberTerm = String.raw`(\d+(?:[ .,]\d{3})*(?:[.,]\d{1,2})?)`
const multiplierTerm = "(?:" + words("thousands").join("|") + ")"
const periodGuard = "(?![ .,]?\\d)(?!\\s*(?:" + words("periods").map(escapePattern).join("|") + "))"
const numberWords = new Map(["ru","en"].flatMap(language => Object.entries(catalog[language].words.numbers).flatMap(([digits, forms]) => forms.map(form => [normalize(form), digits]))))
const numberWordPattern = new RegExp("(?<![\\p{L}])(?:" + [...numberWords.keys()].sort((a,b) => b.length - a.length).join("|") + ")(?![\\p{L}])", "gu")
const budgetPattern = new RegExp(
  "(?:^|\\s)(?:" + words("limits").sort((a,b) => b.length - a.length).map(escapePattern).join("|") + ")\\s*₽?\\s*" + numberTerm +
  "(?:\\s*(" + multiplierTerm + ")\\.?(?![\\p{L}]))?" + periodGuard, "u")
const floorPattern = new RegExp(
  "(?:^|\\s)(?:" + words("floors").sort((a,b) => b.length - a.length).map(escapePattern).join("|") + ")\\s*₽?\\s*" + numberTerm +
  "(?:\\s*(" + multiplierTerm + ")\\.?(?![\\p{L}]))?" + periodGuard, "u")
const rangeTail = "\\s*₽?\\s*" + numberTerm + "(?:\\s*(" + multiplierTerm + ")\\.?(?![\\p{L}]))?" + periodGuard
const rangePattern = new RegExp("(?:^|\\s)(?:" + words("between").map(escapePattern).join("|") + ")\\s*₽?\\s*" + numberTerm + "\\s*(?:-|–|" + words("rangeJoin").map(escapePattern).join("|") + ")" + rangeTail, "u")
const dashPattern = new RegExp("(?:^|\\s)" + numberTerm + "\\s*(?:-|–)" + rangeTail, "u")
const freePattern = new RegExp("(?:^|\\s)(?:" + words("free").map(escapePattern).join("|") + ")(?![\\p{L}])", "u")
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
  text = text.replace(/\u00a0|\u202f/g," ").replace(/[$€£]/g," usd ")
  text = text.replace(numberWordPattern, word => numberWords.get(word))
  for (const pattern of [rangePattern, dashPattern]) {
    const range = text.match(pattern)
    if(!range || parsed.budget !== null) continue
    const [low, high] = [amountOf(range[1]), amountOf(range[2])]
    if(pattern === dashPattern && !range[3] && high < 100 || low > high * (range[3] ? 1000 : 1)) continue
    parsed.floor = range[3] && low <= high ? low * 1000 : low
    parsed.budget = amountOf(range[2], range[3])
    text = text.replace(range[0]," ")
  }
  for (const [pattern, key] of [[budgetPattern,"budget"],[floorPattern,"floor"]]) {
    if(parsed[key] !== null) continue
    const price = text.match(pattern)
    if(!price) continue
    const amount = amountOf(price[1], price[2])
    if(Number.isFinite(amount)) parsed[key] = amount
    text = text.replace(price[0]," ")
  }
  if(freePattern.test(text)) {
    parsed.budget = 0
    text = text.replace(freePattern," ")
  }
  const publicPrice = publicPricePhrases.find(phrase => text.includes(phrase))
  if(publicPrice) {
    parsed.known = true
    text = text.replace(publicPrice," ")
  }
  return readTerms(text, parsed)
}
function amountOf(number, multiplier) {
  return Number(number.replace(/[ .,](?=\d{3}(?!\d))/g,"").replace(",",".")) * (multiplier ? 1000 : 1)
}
function descriptions(p, criteria = conditions) {
  const reasons = []
  for (const platform of missingPlatforms(p, criteria.platform)) reasons.push(t("unknownPlatform").replace("{value}",platform))
  if(criteria.budget !== null || criteria.floor !== null) {
    if(p.priceFrom == null) reasons.push(t("noAmount"))
    else if(criteria.budget !== null && p.priceFrom > criteria.budget) reasons.push(t("overBudget"))
    else if(criteria.floor !== null && p.priceFrom < criteria.floor) reasons.push(t("belowFloor"))
  } else if(criteria.known && p.priceFrom == null) reasons.push(t("noPublic"))
  return reasons
}
function partition(criteria = conditions, onlySaved = savedOnly) {
  const relevant = products.filter(p => {
    if(onlySaved && !saved.has(p.id)) return false
    if(criteria.category && p.category !== criteria.category || criteria.audience && p.audience !== criteria.audience) return false
    return textMatches(p, criteria.text)
  })
  const position = (a,b) => {
    if(sort === "price") return (a.priceFrom ?? Infinity) - (b.priceFrom ?? Infinity) || localName(a,"name").localeCompare(localName(b,"name"),locale)
    if(sort === "name") return localName(a,"name").localeCompare(localName(b,"name"),locale)
    if(criteria.cheap || criteria.budget !== null || criteria.floor !== null) return (a.priceFrom ?? Infinity) - (b.priceFrom ?? Infinity)
    return 0
  }
  return {
    exact: relevant.filter(p => !descriptions(p, criteria).length).sort(position),
    alternatives: relevant.filter(p => descriptions(p, criteria).length).sort((a,b) => descriptions(a, criteria).length - descriptions(b, criteria).length || position(a,b))
  }
}
function chipsFor(c) {
  return [["category",c.category && t(c.category)], ["audience",c.audience && t(c.audience)], ["platform",c.platform], ["budget",c.budget !== null && (c.budget === 0 ? t("free") : t("limit")+" "+money(c.budget))], ["floor",c.floor !== null && t("from")+" "+money(c.floor)], ["known",c.known && t("known")], ["cheap",c.cheap && t("cheapFirst")], ["text",c.text]].filter(([,label]) => Boolean(label))
}
const partitionFor = criteria => partition(criteria)
const chips = () => chipsFor(conditions)
function describeQuery(value) {
  const phrasing = t("queryPhrases")
  const parts = []
  if (value.category) parts.push(t("assist")[value.category+"Query"])
  if (value.audience) parts.push(phrasing[value.audience])
  if (value.platform) parts.push(phrasing.platform.replace("{value}",value.platform.replaceAll(anyPlatformSeparator," "+catalog[locale].words.or[0]+" ")))
  const amount = number => new Intl.NumberFormat(locale,{maximumFractionDigits:2}).format(number)
  if (value.budget === 0) parts.push(phrasing.free)
  else if (value.budget !== null) parts.push(phrasing.budget.replace("{value}",amount(value.budget)))
  if (value.floor !== null) parts.push(phrasing.floor.replace("{value}",amount(value.floor)))
  if (value.known) parts.push(phrasing.known)
  if (value.cheap) parts.push(phrasing.cheap)
  if (value.text) parts.push(value.text)
  const phrase = parts.join(" ")
  return phrase.charAt(0).toLocaleUpperCase(locale) + phrase.slice(1)
}
function setConditions(value) {
  conditions = value
  query = describeQuery(value)
}
