import { useSearchParams } from "react-router"
import { BuyerProfile, buyerProfileId } from "@/features/catalog-search/buyer-profile"
import { DemoSwitch } from "@/features/demo-switch/demo-switch"
import { useDemoLayer } from "@/shared/demo-layer"
import styles from "./store-menu.module.css"

export function DemoControls({ buyer }: { readonly buyer: boolean }) {
  const enabled = useDemoLayer()
  const [params, setParams] = useSearchParams()

  function changeProfile(id: number | null) {
    const next = new URLSearchParams(params)
    if (id === null) next.delete("profile")
    else next.set("profile", String(id))
    setParams(next)
  }

  return (
    <div className={styles.demoControls}>
      <DemoSwitch />
      {enabled && buyer && <BuyerProfile value={buyerProfileId(params)} onChange={changeProfile} />}
    </div>
  )
}
