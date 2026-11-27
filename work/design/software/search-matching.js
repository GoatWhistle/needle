const lookupTerms = new Map()
for (const key of ["office", "security", "business", "home"]) {
  for (const word of words(key)) lookupTerms.set(word, word)
}
for (const p of products) {
  for (const label of namesOf(p)) {
    for (const token of label.match(/[\p{L}\d]+/gu) || []) {
      if (!lookupTerms.has(normalize(token))) lookupTerms.set(normalize(token), token)
    }
  }
}
for (const [alias, platform] of platformNames) lookupTerms.set(alias, platform)

const ignoredWords = new Set(words("stop"))
const keyboardRows = ["qwertyuiop[]asdfghjkl;'zxcvbnm,.", "йцукенгшщзхъфывапролджэячсмитьбю"]
const latinLookalikes = {а:"a", е:"e", о:"o", р:"p", с:"c", х:"x", у:"y", к:"k", м:"m", т:"t", в:"b", н:"h"}
function fromOtherLayout(token) {
  const latin = /[a-z]/.test(token)
  const source = keyboardRows[latin ? 0 : 1]
  const target = keyboardRows[latin ? 1 : 0]
  const result = []
  for (const character of token) {
    const index = source.indexOf(latin ? (latinLookalikes[character] || character) : character)
    if (index < 0) return ""
    result.push(target[index])
  }
  return result.join("")
}

function singleEdit(a, b) {
  if (Math.abs(a.length - b.length) > 1) return false
  let i = 0
  while (i < a.length && a[i] === b[i]) i++
  if (a.length !== b.length) {
    const [shorter, longer] = a.length < b.length ? [a,b] : [b,a]
    return a.length >= 5 && shorter.slice(i) === longer.slice(i + 1)
  }
  if (a[i] === b[i + 1] && a[i + 1] === b[i] && a.slice(i + 2) === b.slice(i + 2)) return true
  return a.length >= 5 && a.slice(i + 1) === b.slice(i + 1)
}

function correctedToken(term) {
  if (term.length < 2 || term.length > 48 || lookupTerms.has(term) || ignoredWords.has(term) || conceptOf(term)?.kind === "foreign") return null
  const shifted = fromOtherLayout(term)
  if (lookupTerms.has(shifted)) return lookupTerms.get(shifted)
  if (ignoredWords.has(shifted)) return shifted
  if (term.length < 4 || !/^[\p{L}]+$/u.test(term)) return null
  const candidates = new Map()
  for (const [spelling, value] of lookupTerms) {
    if (!singleEdit(term, spelling)) continue
    const concept = conceptOf(spelling)
    const key = concept && concept.kind !== "stop" ? concept.kind + ":" + concept.value : value
    if (!candidates.has(key)) candidates.set(key, value)
    if (candidates.size > 1) return null
  }
  return candidates.size ? [...candidates.values()][0] : null
}

function correctedQuery(raw, initial) {
  const unknown = new Set(tokensOf(initial.text))
  return raw.replace(/[\p{L}\d.,;'\[\]]+/gu, original => {
    const term = normalize(original)
    if (!tokensOf(term).some(word => unknown.has(word))) return original
    const direct = correctedToken(term)
    if (direct) return direct
    return original.replace(/[\p{L}\d]+/gu, word => unknown.has(normalize(word)) ? correctedToken(normalize(word)) || word : word)
  })
}

const isName = term => products.some(product => spanMatches([term], product, false, true))

function isNoise(term) {
  return !conceptOf(term) && !isLink(term, "or") && !isLink(term, "not") && !isPriceWord(term) && !/\d/.test(term) && !isName(term)
}

function deadClauses(text) {
  return clausesOf(tokensOf(text)).filter(clause => !products.some(product => termsMatch(product, clause.terms))).length
}

function relaxedQuery(text, parsed) {
  const terms = tokensOf(text)
  const noise = new Set(tokensOf(parsed.text).filter(isNoise))
  if (!noise.size || terms.some((term, i) => noise.has(term) && i && isName(terms[i - 1]) && i + 1 < terms.length && (isName(terms[i + 1]) || conceptOf(terms[i + 1]) && conceptOf(terms[i + 1]).kind !== "stop"))) return null
  return text.replace(/[\p{L}\d'’-]+/gu, chunk => {
    const parts = tokensOf(chunk)
    return parts.some(part => noise.has(part)) && parts.every(part => noise.has(part) || conceptOf(part)?.kind === "stop") ? "" : chunk
  }).replace(/\s+([,.!?;:])/g, "$1").replace(/\s{2,}/g, " ").replace(/^[\s,.;:]+|[\s,;:]+$/g, "")
}

function interpretQuery(raw, allowCorrection = true) {
  const initial = parseQuery(raw)
  const unchanged = {conditions:initial, correction:null}
  if (!allowCorrection || !initial.text || raw.length > 256) return unchanged
  const before = partition(initial, false)
  if ((before.exact.length || before.alternatives.length) && !deadClauses(initial.text)) return unchanged
  const corrected = correctedQuery(raw, initial)
  const candidate = raw === corrected ? initial : parseQuery(corrected)
  if (raw !== corrected && Object.values(candidate).some(value => value !== "" && value !== null && value !== false) &&
    !deadClauses(candidate.text) && partition(candidate, false).exact.length) return {conditions:candidate, correction:{original:raw, corrected}}
  const relaxed = relaxedQuery(corrected, candidate)
  if (!relaxed) return unchanged
  const loose = parseQuery(relaxed)
  const groups = partition(loose, false)
  if (!loose.category && !loose.text || deadClauses(loose.text) || !groups.exact.length && !groups.alternatives.length) return unchanged
  return {conditions:loose, correction:{original:raw, corrected:relaxed}}
}
