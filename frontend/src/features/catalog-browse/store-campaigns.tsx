import { useEffect, useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { staggerStyle } from "@/shared/motion"
import { Button, Icon, SectionHeader } from "@/shared/ui"
import styles from "./store-campaigns.module.css"

const campaigns = ["office", "astra"] as const
let presented = false

export function StoreCampaigns({ onSearch }: { readonly onSearch: (query: string) => void }) {
  const { t } = useTranslation()
  const [introduce] = useState(() => !presented && !document.querySelector(":focus-visible"))
  useEffect(() => {
    presented = true
  }, [])
  return (
    <div className={styles.campaigns} data-intro={introduce}>
      {campaigns.map((campaign, index) => (
        <div
          className={styles.campaign}
          data-campaign={campaign}
          key={campaign}
          style={staggerStyle(index)}
        >
          <img
            className={styles.photograph}
            src={`/design/store-${campaign}.webp`}
            alt=""
            width={1280}
            height={426}
            decoding="async"
          />
          <div className={styles.title}>
            <SectionHeader
              id={`campaign-${campaign}`}
              title={t(`search:campaign.${campaign}.title`)}
            />
          </div>
          <Button
            className={styles.action}
            aria-describedby={`campaign-${campaign}`}
            onClick={() => onSearch(t(`search:campaign.${campaign}.query`, { lng: "ru" }))}
          >
            <span className={styles.actionLabel}>
              {t(`search:campaign.${campaign}.action`)}
              <Icon name="arrow-right" size="sm" />
            </span>
          </Button>
        </div>
      ))}
    </div>
  )
}
