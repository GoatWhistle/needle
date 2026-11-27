import { readFileSync, writeFileSync } from "node:fs"
import { createContext, runInContext } from "node:vm"
import { performance } from "node:perf_hooks"

const software = name => readFileSync(new URL("../software/" + name, import.meta.url), "utf8")
const own = name => readFileSync(new URL(name, import.meta.url), "utf8")
const products = JSON.parse(software("data.json"))
const sets = JSON.parse(own("queries.json"))
const split = process.argv[2] || "all"
const reportPath = process.argv[3]

const dictionary = language => ({...JSON.parse(software(language + ".json")), assist:JSON.parse(software("search-words-" + language + ".json"))})
const data = JSON.stringify({ru:dictionary("ru"), en:dictionary("en"), products})
const scope = createContext({
  location:{search:""}, URLSearchParams, window:{addEventListener() {}},
  document:{querySelector:selector => selector === "#data" ? {textContent:data} : null}
})
runInContext(["query-language.js","model.js","search-matching.js","templates.js","suggestions.js"].map(software).join("\n"), scope)
const search = raw => {
  scope.__q = raw
  return runInContext("(() => { const r = interpretQuery(__q); const g = partition(r.conditions, false); return {exact:g.exact.map(p => p.id), alternatives:g.alternatives.map(p => p.id)} })()", scope)
}

function oracle(intent) {
  if (intent.none) return {exact:[], alternatives:[]}
  const candidates = products.filter(p =>
    (!intent.ids || intent.ids.includes(p.id)) &&
    !(intent.exclude || []).includes(p.id) &&
    (!intent.category || p.category === intent.category) &&
    (!intent.audience || p.audience === intent.audience))
  const satisfied = p =>
    (!intent.platform || p.platforms.includes(intent.platform)) &&
    (intent.platforms || []).every(platform => p.platforms.includes(platform)) &&
    (!intent.anyPlatforms || intent.anyPlatforms.some(platform => p.platforms.includes(platform))) &&
    (intent.minPrice == null || (p.priceFrom != null && p.priceFrom >= intent.minPrice)) &&
    (intent.budget == null || (p.priceFrom != null && p.priceFrom <= intent.budget)) &&
    (!intent.known || p.priceFrom != null)
  return {exact:candidates.filter(satisfied).map(p => p.id), alternatives:candidates.filter(p => !satisfied(p)).map(p => p.id)}
}

const sameSet = (a, b) => a.length === b.length && a.every(id => b.includes(id))
const ratio = (num, den) => den ? num / den : null
const pct = value => value === null ? "n/a" : (100 * value).toFixed(1) + "%"

function dcg(list, gains) {
  return list.reduce((sum, id, i) => sum + (gains.get(id) || 0) / Math.log2(i + 2), 0)
}

function evaluate(queries) {
  let exactHits = 0, fullHits = 0, tp = 0, fp = 0, fn = 0
  let answerable = 0, zero = 0, outOfScope = 0, outOfScopeLeak = 0
  let navigational = 0, reciprocal = 0, ndcg = 0, ranked1 = 0, topHits = 0
  const failures = []
  const timings = []
  for (const {q, intent, top} of queries) {
    const expected = oracle(intent)
    const started = performance.now()
    const got = search(q)
    timings.push(performance.now() - started)
    const exactOk = sameSet(got.exact, expected.exact)
    const fullOk = exactOk && sameSet(got.alternatives, expected.alternatives)
    exactHits += exactOk
    fullHits += fullOk
    tp += got.exact.filter(id => expected.exact.includes(id)).length
    fp += got.exact.filter(id => !expected.exact.includes(id)).length
    fn += expected.exact.filter(id => !got.exact.includes(id)).length
    if (expected.exact.length) { answerable++; if (!got.exact.length) zero++ }
    if (intent.none) { outOfScope++; if (got.exact.length + got.alternatives.length) outOfScopeLeak++ }
    const ranked = [...got.exact, ...got.alternatives]
    if (intent.ids?.length && expected.exact.length) {
      navigational++
      const rank = ranked.findIndex(id => expected.exact.includes(id))
      reciprocal += rank < 0 ? 0 : 1 / (rank + 1)
    }
    const gains = new Map([...expected.exact.map(id => [id, 2]), ...expected.alternatives.map(id => [id, 1])])
    const ideal = [...expected.exact, ...expected.alternatives]
    ndcg += ideal.length ? dcg(ranked, gains) / dcg(ideal, gains) : ranked.length ? 0 : 1
    if (top) { ranked1++; if (got.exact[0] === top) topHits++ }
    if (!fullOk || (top && got.exact[0] !== top)) failures.push({q, expected, got})
  }
  timings.sort((a, b) => a - b)
  const precision = ratio(tp, tp + fp), recall = ratio(tp, tp + fn)
  return {
    n:queries.length,
    exactSetAccuracy:exactHits / queries.length,
    fullAccuracy:fullHits / queries.length,
    precision, recall,
    f1:precision && recall ? 2 * precision * recall / (precision + recall) : 0,
    zeroResultRate:ratio(zero, answerable),
    outOfScopeLeakRate:ratio(outOfScopeLeak, outOfScope),
    navigationalMrr:ratio(reciprocal, navigational),
    ndcg:ndcg / queries.length,
    topPrecision:ratio(topHits, ranked1),
    p95ms:timings[Math.floor(0.95 * (timings.length - 1))],
    failures
  }
}

const noiseWords = {ru:["удобный", "проверенный", "современный", "быстрый", "популярный", "стабильный"], en:["reliable", "fast", "simple", "popular", "modern", "stable"]}
sets.noise = ["dev", "test", "hard", "stress"].flatMap(name => sets[name]).filter(({intent}) => !intent.none).map(({q, intent}, i) => {
  const pool = /[а-яё]/i.test(q) ? noiseWords.ru : noiseWords.en
  const word = pool[i % pool.length]
  return {q:i % 2 ? q + " " + word : word + " " + q, intent}
})
const chosen = split === "all" ? Object.keys(sets) : [split]
const minimum = Number(process.env.MIN_EXACT_ACCURACY || 0)
let belowMinimum = false
const lines = []
for (const name of chosen) {
  const r = evaluate(sets[name])
  if (!["fresh", "blind", "holdout", "noise"].includes(name) && r.exactSetAccuracy < minimum) belowMinimum = true
  lines.push(`## ${name} (n=${r.n})`, "",
    "| Metric | Value |", "|---|---|",
    `| Exact-set accuracy | ${pct(r.exactSetAccuracy)} |`,
    `| Full accuracy (exact + alternatives) | ${pct(r.fullAccuracy)} |`,
    `| Precision (exact, micro) | ${pct(r.precision)} |`,
    `| Recall (exact, micro) | ${pct(r.recall)} |`,
    `| F1 | ${pct(r.f1)} |`,
    `| Zero-result rate, answerable queries | ${pct(r.zeroResultRate)} |`,
    `| Out-of-catalogue leak rate | ${pct(r.outOfScopeLeakRate)} |`,
    `| Navigational MRR | ${r.navigationalMrr?.toFixed(3) ?? "n/a"} |`,
    `| nDCG (exact=2, alternative=1) | ${r.ndcg.toFixed(3)} |`,
    `| Precision@1, ranking queries | ${pct(r.topPrecision)} |`,
    `| p95 latency, ms | ${r.p95ms.toFixed(2)} |`, "")
  if (process.env.SHOW_FAILURES) for (const f of r.failures) lines.push(`- \`${f.q}\` expected ${JSON.stringify(f.expected)} got ${JSON.stringify(f.got)}`)
  lines.push("")
}
const text = lines.join("\n")
if (reportPath) writeFileSync(reportPath, text)
console.log(text)
if (belowMinimum) {
  console.error(`Exact-set accuracy fell below ${minimum}`)
  process.exit(1)
}
