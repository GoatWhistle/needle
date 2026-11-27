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
  if (term.length < 2 || term.length > 48 || lookupTerms.has(term) || ignoredWords.has(term)) return null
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

function interpretQuery(raw, allowCorrection = true) {
  const initial = parseQuery(raw)
  const unchanged = {conditions:initial, correction:null}
  if (!allowCorrection || !initial.text || raw.length > 256) return unchanged
  const before = partition(initial, false)
  if (before.exact.length || before.alternatives.length) return unchanged
  const unknown = new Set(tokensOf(initial.text))
  const corrected = raw.replace(/[\p{L}\d.,;'\[\]]+/gu, original => {
    const term = normalize(original)
    if (!tokensOf(term).some(word => unknown.has(word))) return original
    const direct = correctedToken(term)
    if (direct) return direct
    return original.replace(/[\p{L}\d]+/gu, word => unknown.has(normalize(word)) ? correctedToken(normalize(word)) || word : word)
  })
  if (raw === corrected) return unchanged
  const candidate = parseQuery(corrected)
  if (!Object.values(candidate).some(value => value !== "" && value !== null && value !== false)) return unchanged
  if (!partition(candidate, false).exact.length) return unchanged
  return {conditions:candidate, correction:{original:raw, corrected}}
}
