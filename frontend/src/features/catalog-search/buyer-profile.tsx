import { useQuery } from "@tanstack/react-query"
import { profiles } from "@/entities/catalog"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { ErrorState, Select } from "@/shared/ui"

const segments = {
  smb: "search:segmentSmb",
  corporate: "search:segmentCorporate",
  government: "search:segmentGovernment",
  individual: "search:segmentIndividual",
} as const

export function buyerProfileId(params: URLSearchParams): number | null {
  const id = Number(params.get("profile"))
  return Number.isSafeInteger(id) && id > 0 ? id : null
}

export function BuyerProfile({
  value,
  onChange,
  hideLabel = false,
}: {
  hideLabel?: boolean
  value: number | null
  onChange: (id: number | null) => void
}) {
  const { t } = useTranslation()
  const errors = useErrorText()
  const result = useQuery({
    queryKey: ["buyer-profiles"],
    queryFn: ({ signal }) => profiles(signal),
    staleTime: Infinity,
  })
  if (result.isError) {
    return (
      <ErrorState
        title={t("search:profilesError")}
        description={errors(result.error)}
        onRetry={() => void result.refetch()}
      />
    )
  }
  const options = [
    { value: "", label: t("search:profileAnonymous") },
    ...(result.data ?? []).map((profile) => ({
      value: String(profile.id),
      label: t("search:profileOption", {
        name: profile.name,
        segment: t(segments[profile.segment]),
      }),
    })),
  ]
  return (
    <Select
      hideLabel={hideLabel}
      label={t("search:profileLabel")}
      value={value === null ? "" : String(value)}
      onChange={(next) => onChange(next === "" ? null : Number(next))}
      disabled={result.isPending}
      options={options}
    />
  )
}
