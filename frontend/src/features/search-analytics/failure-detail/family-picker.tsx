import { useState } from "react"
import { type FamilyChoice, useGapFamilies } from "@/entities/search-analytics"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { Button, Select, TextField } from "@/shared/ui"

interface FamilyPickerProps {
  readonly selected: FamilyChoice | null
  readonly onSelect: (family: FamilyChoice | null) => void
  readonly suggestedFamily: number | null
  readonly disabled: boolean
}

export function FamilyPicker({ selected, onSelect, suggestedFamily, disabled }: FamilyPickerProps) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const [query, setQuery] = useState("")
  const families = useGapFamilies(query.trim())
  const choices = new Map(families.data?.map((family) => [family.id, family]))
  if (selected) choices.set(selected.id, selected)
  const options = [
    { value: "", label: t("staff:gaps.chooseFamily") },
    ...Array.from(choices.values(), (family) => ({
      value: String(family.id),
      label: t(
        family.id === suggestedFamily ? "staff:gaps.suggestedFamily" : "staff:gaps.familyOption",
        { name: family.name, vendor: family.vendor },
      ),
    })),
  ]
  return (
    <>
      <TextField
        label={t("staff:gaps.findFamily")}
        value={query}
        maxLength={256}
        prefix="search"
        disabled={disabled}
        onChange={(event) => setQuery(event.target.value)}
      />
      <Select
        label={t("staff:gaps.family")}
        value={selected ? String(selected.id) : ""}
        options={options}
        disabled={disabled}
        onChange={(value) => onSelect(choices.get(Number(value)) ?? null)}
      />
      <div role="status">
        {families.isFetching && t("staff:gaps.loadingFamilies")}
        {families.data?.length === 0 && t("staff:gaps.noFamilies")}
        {families.isError && (
          <>
            <p>{errorText(families.error)}</p>
            <Button icon="refresh" variant="secondary" onClick={() => void families.refetch()}>
              {t("common:action.retry")}
            </Button>
          </>
        )}
      </div>
    </>
  )
}
