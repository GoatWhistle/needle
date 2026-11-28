import { LOCALES, useTranslation } from "@/shared/i18n"

const groups = ["edition", "term", "licence"] as const

function words(value: string) {
  return (
    value
      .toLowerCase()
      .normalize("NFD")
      .replace(/\p{M}/gu, "")
      .match(/[\p{L}\p{N}]+/gu) ?? []
  )
}

export function useOfferFacts(attributes: Record<string, string[]>, matched: readonly string[]) {
  const { t } = useTranslation()
  const unknown = new Set(
    LOCALES.flatMap((lng) => t("search:offerFactKeys.unknown", { lng }).split(",")),
  )
  const entries = new Map(
    Object.entries(attributes).map(([key, values]) => [key.toLowerCase(), values]),
  )
  const query = new Set(
    matched.flatMap(words).filter((word) => word.length > 2 || /^\d+$/.test(word)),
  )
  return groups.flatMap((group) => {
    const values = LOCALES.flatMap((lng) =>
      t(`search:offerFactKeys.${group}`, { lng })
        .split(",")
        .flatMap((name) => entries.get(name.toLowerCase()) ?? []),
    )
    const meaningful = values.filter(
      (value) => value.trim() && !unknown.has(value.trim().toLowerCase()),
    )
    const matching = meaningful.find((value) => words(value).some((word) => query.has(word)))
    const value = matching ?? meaningful[0]
    return value ? [{ group, value, matched: matching !== undefined }] : []
  })
}
