import type { SearchResult } from "@/entities/catalog"
import { useFormatters, useTranslation } from "@/shared/i18n"
import { Disclosure, SectionHeader } from "@/shared/ui"
import { Meter } from "@/shared/ui/data-display/meter/meter"
import styles from "./search-trace.module.css"
import { TraceDetails } from "./trace-details"
import { useTraceStory } from "./use-trace-story"

const modes = {
  live: "search:modeLive",
  rules: "search:modeRules",
  cache_only: "search:modeCache",
} as const

export function SearchTrace({ result }: { readonly result: SearchResult }) {
  const { t } = useTranslation()
  const format = useFormatters()
  const stages = useTraceStory(result)
  const total = result.trace.duration_ms
  const mode = modes[result.trace.model_mode as keyof typeof modes]
  const longest = Math.max(1, ...stages.map((stage) => stage.elapsed))
  const title =
    typeof total === "number"
      ? t("search:story.title", { seconds: format.number(total / 1000, 1) })
      : t("search:trace")
  return (
    <section className={styles.story} aria-label={t("search:trace")}>
      <SectionHeader
        id="search-trace"
        as="h3"
        title={title}
        description={mode ? t(mode) : undefined}
      />
      <ol className={styles.stages}>
        {stages.map((stage) => (
          <li key={stage.key}>
            <div className={styles.body}>
              <strong>{stage.title}</strong>
              {stage.details.map((detail) => (
                <p key={detail}>{detail}</p>
              ))}
            </div>
            <div className={styles.time}>
              <span>
                {stage.elapsed < 1
                  ? t("search:story.instant")
                  : t("search:duration", { value: format.number(stage.elapsed, 0) })}
              </span>
              <Meter aria-hidden="true" max={longest} value={stage.elapsed} />
            </div>
          </li>
        ))}
      </ol>
      <Disclosure label={t("search:story.technical")} closeLabel={t("search:story.hide")}>
        <TraceDetails trace={result.trace} />
      </Disclosure>
    </section>
  )
}
