import { CommercePreview } from "@/features/commerce-preview"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"

export function StorefrontPage() {
  const { t } = useTranslation()
  useDocumentTitle(t("home:demo.title"))
  return (
    <>
      <h1 className="visually-hidden" tabIndex={-1}>
        {t("home:demo.title")}
      </h1>
      <CommercePreview mode="storefront" />
    </>
  )
}
