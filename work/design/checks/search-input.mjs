import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { createContext, runInContext } from "node:vm"

const source = name => readFileSync(new URL("../software/" + name, import.meta.url), "utf8")
const dictionary = language => ({...JSON.parse(source(language + ".json")), assist:JSON.parse(source("search-words-" + language + ".json"))})
const data = JSON.stringify({ru:dictionary("ru"), en:dictionary("en"), products:JSON.parse(source("data.json"))})
const scope = createContext({
  location:{search:""}, URLSearchParams, window:{addEventListener() {}},
  document:{querySelector:selector => selector === "#data" ? {textContent:data} : null}
})
const run = code => runInContext(code, scope)
run(["query-language.js","model.js","search-matching.js","templates.js","suggestions.js"].map(source).join("\n"))
const interpret = (query, allow = true) => run("interpretQuery(" + JSON.stringify(query) + "," + allow + ")")

for (const [raw, field, expected] of [
  ["jabc", "category", "office"],
  ["jabс", "category", "office"],
  ["jabc lkz ,bpytcf", "audience", "business"],
  ["линуск", "platform", "Linux"],
  ["Lniux", "platform", "Linux"],
  ["Офис для бизнсеа", "audience", "business"],
  ["Office for busniess", "audience", "business"],
  ["Kaspersyk", "text", "kaspersky"]
]) {
  const result = interpret(raw)
  assert.equal(result.conditions[field], expected, raw)
  assert.equal(result.correction?.original, raw, raw)
  assert.notEqual(result.correction.corrected, raw)
  assert.ok(run("partition(" + JSON.stringify(result.conditions) + ", false).exact.length") > 0, raw)
  assert.equal(interpret(raw, false).correction, null)
}
for (const raw of ["Office", "Dr.Web", "j", "qzz9u", "море", "linux", "lkz", "Lniux до 1 ₽", "jabc qzz9u"]) {
  assert.equal(interpret(raw).correction, null, raw)
}
for (const language of ["ru", "en"]) {
  run("locale=" + JSON.stringify(language))
  for (const q of ["", "офи", "r7", "Kaspersyk", "Linux"]) {
    const groups = run("suggestionGroups(" + JSON.stringify(q) + ")")
    for (const [, rows] of groups) {
      for (const row of rows) {
        const exact = run("partition(parseQuery(" + JSON.stringify(row.value) + "),false).exact.length")
        assert.ok(exact > 0, row.value)
        if (!row.image) assert.equal(row.detail, run("suggestionCount(" + exact + ")"))
      }
    }
  }
  assert.ok(run("suggestionGroups('r7')[0][1].some(row => row.image && row.detail)"))
  assert.ok(run("suggestionGroups('qzz9u').every(([,rows]) => rows.length === 0)"))
}
assert.equal(run(`highlightedTitle("A<&B", ["a"])`), "<mark>A</mark>&lt;&amp;B")
console.log("Search corrections, original-query mode, bilingual suggestions and counts passed.")
