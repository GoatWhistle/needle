import { useState } from "react"
import { CommercePreview } from "@/features/commerce-preview"
import { useTranslation } from "@/shared/i18n"
import { ButtonLink, Segmented } from "@/shared/ui"
import styles from "./button-examples.module.css"
import { Study } from "./study"

const cases = ["platform", "budget", "empty"] as const

export function CommerceExample() {
  const { t } = useTranslation()
  const [selected, setSelected] = useState<(typeof cases)[number]>("platform")
  const query = t(`design:searchCases.${selected}.query`)
  const options = cases.map((value) => ({ value, label: t(`design:searchCases.${value}.name`) }))
  return (
    <Study
      id="commerce"
      title={t("design:chapters.commerce")}
      description={t("design:commerceHint")}
    >
      <div className={styles.row}>
        <Segmented
          label={t("design:searchCases.label")}
          options={options}
          value={selected}
          onChange={setSelected}
        />
        <ButtonLink
          to={{ pathname: "/demo", search: new URLSearchParams({ q: query }).toString() }}
          variant="secondary"
          size="compact"
          icon="search"
        >
          {t("home:demo.action")}
        </ButtonLink>
      </div>
      <p className={styles.status} role="status">
        {t(`design:searchCases.${selected}.hint`)}
      </p>
      <CommercePreview key={selected} mode="commerce" initialQuery={query} />
    </Study>
  )
}
