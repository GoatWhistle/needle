import { readFileSync } from "node:fs"
import { tokens } from "../system/load-tokens.mjs"

const read = name => readFileSync(new URL(name, import.meta.url), "utf8")

const selectSource = name => readFileSync(new URL("../../../frontend/src/shared/ui/forms/select/"+name,import.meta.url),"utf8")
const sharedStyle = name => read("../../../frontend/src/shared/styles/"+name)

const dictionary = locale => ({
  ...JSON.parse(read(locale+".json")),
  assist: JSON.parse(read("search-words-"+locale+".json")),
  proof: JSON.parse(read("proof-"+locale+".json")),
})

export function renderSoftwarePage() {
  const data = {
    ru: dictionary("ru"),
    en: dictionary("en"),
    products: JSON.parse(read("data.json")),
  }
  const styles = [tokens, sharedStyle("scrollbars.css"), read("catalogue.css"), read("products.css"),
    read("controls.css"), read("discovery.css"), read("suggestions.css"), read("proof.css"), read("result-motion.css"),
    selectSource("select.module.css"), read("pickers.css"), read("layer-motion.css"), read("action-motion.css"),
    sharedStyle("saved-motion.css")].join("\n")
  const scripts = [selectSource("option-list.js"), selectSource("picker.js"), ...["query-language.js", "model.js", "action-motion.js", "templates.js",
    "search-matching.js", "suggestions.js", "layer-motion.js", "proof.js", "inspection.js", "query-state.js",
    "result-motion.js", "interactions.js"].map(read)].join("\n")
  return read("index.html").replace("STYLES", () => styles)
    .replace("CATALOGUE_DATA", () => JSON.stringify(data).replaceAll("<", "\\u003c"))
    .replace("SCRIPTS", () => scripts)
}
