import { useSearchParams } from "react-router"
import { BuyerProfile, buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { useTranslation } from "@/shared/i18n"
import styles from "./profile-picker.module.css"

export function ProfilePicker() {
  const { t } = useTranslation()
  const [params, setParams] = useSearchParams()
  function change(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }
  return (
    <div className={styles.profile}>
      <span className={styles.caption} aria-hidden="true">
        {t("search:profileLabel")}
      </span>
      <BuyerProfile value={buyerProfileId(params)} onChange={change} hideLabel />
    </div>
  )
}
