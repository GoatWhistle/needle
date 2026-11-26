import { groups } from "virtual:needle-token-groups"
import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Disclosure, Icon, SectionHeader, TextField } from "@/shared/ui"
import { Study } from "../study"
import { useTokenValues } from "../token-values"
import styles from "./token-library.module.css"

const GROUPS = [
  "semantic",
  "space",
  "typography",
  "radius",
  "motion",
  "elevation",
  "palette",
] as const
const names = Object.values(groups).flat()

export function TokenLibrary() {
  const { t } = useTranslation()
  const [query, setQuery] = useState("")
  const values = useTokenValues(names)
  const term = query.trim().toLowerCase()
  const matches = GROUPS.map((group) => ({
    group,
    tokens: (groups[group] ?? []).filter(
      (token) => token.includes(term) || (values.get(token) ?? "").toLowerCase().includes(term),
    ),
  })).filter(({ tokens }) => tokens.length > 0)
  return (
    <Study id="tokens" title={t("design:chapters.tokens")} description={t("design:library.hint")}>
      <div className={styles.tools}>
        <TextField
          type="search"
          prefix="search"
          label={t("design:library.search")}
          placeholder={t("design:library.placeholder")}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
        <div className={styles.downloads}>
          <a href="/design/tokens.css" download="needle-tokens.css">
            <Icon name="download" size="sm" />
            {t("design:library.css")}
          </a>
          <a href="/design/tokens.json" download="needle-tokens.json">
            <Icon name="download" size="sm" />
            {t("design:library.json")}
          </a>
        </div>
      </div>
      <div className={styles.families} key={term ? "search" : "browse"}>
        {matches.map(({ group, tokens }) => {
          const label = t("design:library.count", {
            group: t(`design:library.groups.${group}`),
            count: tokens.length,
          })
          const list = (
            <dl key={group}>
              {tokens.map((token) => (
                <div key={token}>
                  <dt>
                    <code>{token}</code>
                  </dt>
                  <dd>
                    <code>{values.get(token)}</code>
                  </dd>
                </div>
              ))}
            </dl>
          )
          return term ? (
            <section key={group}>
              <SectionHeader as="h3" id={`tokens-${group}`} title={label} />
              {list}
            </section>
          ) : (
            <Disclosure key={group} label={label}>
              {list}
            </Disclosure>
          )
        })}
      </div>
      {matches.length === 0 ? <p role="status">{t("design:library.empty")}</p> : null}
    </Study>
  )
}
