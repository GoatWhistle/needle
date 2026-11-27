var queryLexicon
var productGrams

var cyrillicLatin = {а:"a",б:"b",в:"v",г:"g",д:"d",е:"e",ж:"zh",з:"z",и:"i",й:"y",к:"k",л:"l",м:"m",н:"n",о:"o",п:"p",р:"r",с:"s",т:"t",у:"u",ф:"f",х:"kh",ц:"ts",ч:"ch",ш:"sh",щ:"sch",ъ:"",ы:"y",ь:"",э:"e",ю:"yu",я:"ya"}
var latinCyrillic = {a:"а",b:"в",c:"с",e:"е",h:"н",k:"к",m:"м",o:"о",p:"р",t:"т",x:"х",y:"у"}
function transliterated(value) {
  const script = /\d/.test(value) && /^[a-z\d]+$/.test(value) ? [...value].map(character => latinCyrillic[character] ?? character).join("") : value
  return [...script].map(character => cyrillicLatin[character] ?? character).join("")
    .replaceAll("w", "v").replaceAll("ck", "k").replaceAll("c", "k").replaceAll("x", "ks").replaceAll("ph", "f").replaceAll("y", "i")
}

function commonPrefix(a, b) {
  let i = 0
  while (i < a.length && i < b.length && a[i] === b[i]) i++
  return i
}

var inflection = /^[аеиоуыэюяйьъмхвгнк]*$|^[aeiouys]*$/

function sameWord(token, word) {
  if (token === word) return true
  const shared = commonPrefix(token, word)
  if (Math.min(token.length, word.length) < 5 || shared < 4) return false
  if (shared < Math.max(token.length, word.length) - 4) return false
  return inflection.test(token.slice(shared)) && inflection.test(word.slice(shared))
}

function lexicon() {
  queryLexicon ??= {
    concepts: [
      ...[...platformNames].map(([alias, platform]) => ["platform", alias, platform]),
      ...["office", "security", "business", "home", "cheap", "foreign", "replacement", "stop"].flatMap(key => words(key).map(word => [key, word, key]))
    ],
    known: new Map()
  }
  return queryLexicon
}

function conceptOf(token) {
  const {concepts, known} = lexicon()
  if (!known.has(token)) {
    const hit = concepts.find(([, word]) => sameWord(token, word))
    known.set(token, hit ? {kind:hit[0], value:hit[2]} : null)
  }
  return known.get(token)
}

function namesOf(product) {
  return [product.name.ru, product.name.en, product.vendor.ru, product.vendor.en, ...(product.aliases || [])]
}

function gramsOf(product) {
  productGrams ??= new Map()
  if (!productGrams.has(product.id)) {
    const grams = []
    for (const name of namesOf(product)) {
      const parts = tokensOf(name)
      for (let i = 0; i < parts.length; i++) {
        for (let size = 1; size <= 3 && i + size <= parts.length; size++) {
          const gram = parts.slice(i, i + size).join("")
          const part = parts.slice(i, i + size)
          grams.push({gram, latin:transliterated(gram), single:size === 1, generic:part.every(word => conceptOf(word))})
        }
      }
    }
    productGrams.set(product.id, grams)
  }
  return productGrams.get(product.id)
}

function gramMatches(query, gram, strict) {
  if (gram.startsWith(query)) return true
  if (strict || query.length < 5) return false
  const shared = commonPrefix(query, gram)
  return shared >= query.length - 2 && inflection.test(query.slice(shared))
}

function spanMatches(span, product, compound = false, mention = false) {
  const joined = span.join("")
  const latin = transliterated(joined)
  return gramsOf(product).some(entry => (!compound || entry.single) && (!mention || !entry.generic) &&
    (gramMatches(joined, entry.gram, compound || entry.generic) || gramMatches(latin, entry.latin, compound || entry.generic)))
}

function isLink(term, key) {
  return words(key).includes(term)
}

function nameSpanAt(terms, start, loose = false) {
  for (let size = Math.min(3, terms.length - start); size >= 1; size--) {
    const span = terms.slice(start, start + size)
    if (span.some(term => isLink(term, "or") || isLink(term, "not"))) continue
    const distinctive = loose || span.some(term => !conceptOf(term) && !/^\d+$/.test(term))
    if (!distinctive && size < 2) continue
    if (products.some(product => spanMatches(span, product, !distinctive, !loose))) return size
  }
  return 0
}

function clausesOf(terms) {
  const clauses = [{negative:false, terms:[]}]
  for (const term of terms) {
    if (isLink(term, "or") || isLink(term, "not")) clauses.push({negative:isLink(term, "not"), terms:[]})
    else clauses.at(-1).terms.push(term)
  }
  return clauses.filter(clause => clause.terms.length)
}

function textMatches(product, text) {
  const clauses = clausesOf(tokensOf(text))
  const wanted = clauses.filter(clause => !clause.negative)
  if (wanted.length && !wanted.some(clause => termsMatch(product, clause.terms))) return false
  return !clauses.some(clause => clause.negative && termsMatch(product, clause.terms))
}

function termsMatch(product, terms) {
  const covered = [true]
  for (let end = 1; end <= terms.length; end++) {
    covered[end] = false
    for (let size = 1; size <= Math.min(3, end) && !covered[end]; size++) {
      covered[end] = covered[end - size] && spanMatches(terms.slice(end - size, end), product)
    }
  }
  return covered[terms.length]
}

function readTerms(text, parsed) {
  const terms = tokensOf(text)
  const replacing = terms.some(term => conceptOf(term)?.kind === "replacement")
  const named = []
  const found = []
  let categoryTerm = ""
  for (let i = 0; i < terms.length;) {
    const term = terms[i]
    if (isLink(term, "or") || isLink(term, "not")) {
      const negative = isLink(term, "not")
      const size = nameSpanAt(terms, i + 1, negative)
      if (size && (negative || named.length)) named.push(term, ...terms.slice(i + 1, i + 1 + size))
      i += 1 + size
      continue
    }
    const size = nameSpanAt(terms, i)
    if (size) {
      named.push(...terms.slice(i, i + size))
      i += size
      continue
    }
    i++
    const concept = conceptOf(term)
    if (concept?.kind === "platform") { if (!found.includes(concept.value)) found.push(concept.value) }
    else if (concept?.kind === "office" || concept?.kind === "security") {
      if (!parsed.category) { parsed.category = concept.kind; categoryTerm = term }
    }
    else if (concept?.kind === "business" || concept?.kind === "home") parsed.audience = concept.kind
    else if (concept?.kind === "cheap") parsed.cheap = true
    else if (concept?.kind === "foreign") { if (!replacing) named.push(term) }
    else if (!concept && !/^\d+$/.test(term)) named.push(term)
  }
  parsed.platform = found.join(", ")
  parsed.text = named.join(" ")
  return categoryInName(narrowedByName(parsed, terms), categoryTerm)
}

function narrowedByName(parsed, terms) {
  if (!parsed.text || clausesOf(tokensOf(parsed.text)).length > 1) return parsed
  let text = parsed.text
  for (const term of terms) {
    if (conceptOf(term)?.kind !== "stop" || text.split(" ").includes(term)) continue
    const named = products.filter(product => textMatches(product, text))
    const narrower = named.filter(product => textMatches(product, text + " " + term))
    if (narrower.length && narrower.length < named.length) text += " " + term
  }
  return {...parsed, text}
}

function categoryInName(parsed, categoryTerm) {
  if (!parsed.text || !categoryTerm) return parsed
  const named = products.filter(product => textMatches(product, parsed.text))
  if (!named.length || named.some(product => product.category === parsed.category)) return parsed
  const text = parsed.text + " " + categoryTerm
  return named.some(product => textMatches(product, text)) ? {...parsed, category:"", text} : parsed
}
