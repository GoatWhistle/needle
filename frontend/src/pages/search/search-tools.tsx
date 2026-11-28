import type { SearchResult } from "@/entities/catalog"
import { SearchTrace } from "@/features/catalog-search/search-trace"
import { useTranslation } from "@/shared/i18n"
import { Button } from "@/shared/ui"

export function SearchTools({
  trace,
  comparing,
  onCompare,
}: {
  readonly trace: SearchResult["trace"]
  readonly comparing: boolean
  readonly onCompare: (comparing: boolean) => void
}) {
  const { t } = useTranslation()
  return (
    <>
      <Button
        variant={comparing ? "primary" : "secondary"}
        size="compact"
        icon="compare"
        aria-pressed={comparing}
        onClick={() => onCompare(!comparing)}
      >
        {t("search:lab.compareLink")}
      </Button>
      <SearchTrace trace={trace} />
    </>
  )
}
