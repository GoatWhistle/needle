import { useQuery } from "@tanstack/react-query"
import { type ReactNode, type Ref, useState } from "react"
import { suggest } from "@/entities/catalog"
import { useErrorText, useFormatters, useTranslation } from "@/shared/i18n"
import { ErrorState } from "@/shared/ui"
import {
  SearchCombobox,
  type SearchComboboxHandle,
} from "@/shared/ui/forms/search-combobox/search-combobox"

interface Props {
  readonly endSlot?: ReactNode
  readonly ref?: Ref<SearchComboboxHandle> | undefined
  value: string
  onChange: (value: string) => void
  onSearch: (value: string) => void
  pending: boolean
}

export function SearchForm({ value, onChange, onSearch, pending, endSlot, ref }: Props) {
  const { t } = useTranslation()
  const format = useFormatters()
  const errorText = useErrorText()
  const [open, setOpen] = useState(false)
  const term = value.trim()
  const hints = useQuery({
    queryKey: ["catalog-suggestions", term],
    queryFn: ({ signal }) => suggest(term, signal),
    enabled: open && term.length >= 2,
    retry: false,
  })
  return (
    <search>
      <SearchCombobox
        ref={ref}
        endSlot={endSlot}
        label={t("search:label")}
        placeholder={t("search:placeholder")}
        listLabel={t("search:suggestions")}
        submitLabel={t("search:submit")}
        clearLabel={t("search:clear")}
        maxLength={256}
        value={value}
        pending={pending}
        open={open}
        onOpen={setOpen}
        onChange={onChange}
        onSearch={onSearch}
        options={(hints.data ?? []).map((p) => ({
          id: p.family_id,
          name: p.name,
          vendor: p.vendor,
          detail:
            p.price_kopecks > 0 ? format.money(p.price_kopecks / 100, "RUB") : t("search:quote"),
        }))}
      />
      {open && hints.isError && (
        <ErrorState
          title={t("search:suggestError")}
          description={errorText(hints.error)}
          onRetry={() => void hints.refetch()}
        />
      )}
    </search>
  )
}
