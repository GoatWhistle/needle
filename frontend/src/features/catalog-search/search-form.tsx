import { keepPreviousData, useQuery } from "@tanstack/react-query"
import { type ReactNode, type Ref, useState } from "react"
import { suggest } from "@/entities/catalog"
import { CatalogCover } from "@/entities/catalog/catalog-cover"
import { useStorefrontPrice } from "@/entities/catalog/storefront-price"
import { useDebouncedValue } from "@/shared/hooks"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { ErrorState, Icon } from "@/shared/ui"
import {
  SearchCombobox,
  type SearchComboboxHandle,
} from "@/shared/ui/forms/search-combobox/search-combobox"

const minimumLength = 2

interface Props {
  readonly endSlot?: ReactNode
  readonly ref?: Ref<SearchComboboxHandle> | undefined
  value: string
  onChange: (value: string) => void
  onSearch: (value: string) => void
  pending: boolean
  readonly placeholder: string
  readonly size?: "regular" | "large"
}

export function SearchForm(props: Props) {
  const { value, onChange, onSearch, pending, endSlot, ref, placeholder, size = "regular" } = props
  const { t } = useTranslation()
  const price = useStorefrontPrice()
  const errorText = useErrorText()
  const [open, setOpen] = useState(false)
  const term = value.trim()
  const settled = useDebouncedValue(term, "--delay-debounce")
  const ready = open && term.length >= minimumLength
  const hints = useQuery({
    queryKey: ["catalog-suggestions", settled],
    queryFn: ({ signal }) => suggest(settled, signal),
    enabled: ready && settled.length >= minimumLength,
    placeholderData: keepPreviousData,
    retry: false,
  })
  const found = ready && !hints.isError ? (hints.data ?? []) : []
  const answered = settled === term && !hints.isPlaceholderData && hints.data !== undefined
  function notice() {
    if (!ready) return null
    if (hints.isError)
      return (
        <ErrorState
          title={t("search:suggestError")}
          description={errorText(hints.error)}
          onRetry={() => void hints.refetch()}
        />
      )
    if (found.length) return null
    return <p role="status">{t(answered ? "search:suggestEmpty" : "search:suggestLoading")}</p>
  }
  const literalOption = {
    id: 0,
    name: term,
    vendor: t("search:searchFor"),
    media: <Icon name="search" size="sm" />,
    detail: "",
  }
  return (
    <search>
      <SearchCombobox
        ref={ref}
        endSlot={endSlot}
        label={t("search:label")}
        placeholder={placeholder}
        size={size}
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
        notice={notice()}
        options={[
          ...found.map((p) => ({
            id: p.family_id,
            name: p.name,
            vendor: p.vendor,
            media: <CatalogCover url={p.picture_url} vendor={p.vendor} />,
            detail: price(
              p.storefront ?? {
                available: p.available ?? p.price_kopecks > 0,
                price_kopecks: p.price_kopecks,
                price_varies: false,
              },
            ),
          })),
          ...(found.length ? [literalOption] : []),
        ]}
      />
    </search>
  )
}
