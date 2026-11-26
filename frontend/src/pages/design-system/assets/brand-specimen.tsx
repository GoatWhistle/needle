import { useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { Icon, SectionHeader, Segmented } from "@/shared/ui"
import styles from "./brand-specimen.module.css"

const ARTWORK = ["lockup", "mascot", "wordmark"] as const
const DIMENSIONS = { lockup: [427, 98], mascot: [100, 100], wordmark: [300, 83] } as const
const BACKGROUNDS = ["light", "dark"] as const

export function BrandSpecimen() {
  const { t } = useTranslation()
  const [artwork, setArtwork] = useState<(typeof ARTWORK)[number]>("lockup")

  return (
    <section className={styles.specimen} aria-labelledby="brand-assets">
      <SectionHeader
        as="h3"
        id="brand-assets"
        title={t("design:assets.identity")}
        description={t("design:assets.intro")}
      />
      <Segmented
        className={styles.selector}
        label={t("design:assets.artwork")}
        value={artwork}
        onChange={setArtwork}
        options={ARTWORK.map((value) => ({ value, label: t(`design:assets.${value}`) }))}
      />
      <div className={styles.plates}>
        {BACKGROUNDS.map((background) => {
          const file = `/brand/${artwork}-${background}.svg`
          const surface = t(`design:assets.${background}`)
          return (
            <figure className={styles.plate} key={background} data-surface={background}>
              <div className={styles.stage}>
                <img
                  src={file}
                  className={styles.art}
                  data-artwork={artwork}
                  alt={t(`design:assets.${artwork}Alt`)}
                  width={DIMENSIONS[artwork][0]}
                  height={DIMENSIONS[artwork][1]}
                />
              </div>
              <figcaption className={styles.legend}>
                <span>{surface}</span>
                <a
                  href={file}
                  download
                  aria-label={t("design:assets.downloadArtwork", {
                    asset: t(`design:assets.${artwork}`),
                    background: surface,
                  })}
                >
                  <Icon name="download" size="sm" />
                  {t("design:assets.svg")}
                </a>
              </figcaption>
            </figure>
          )
        })}
      </div>
      <a className={styles.sticker} href="/brand/sticker.svg" download>
        <span className={styles.stickerStage}>
          <img src="/brand/sticker.svg" width={64} height={48} alt="" />
        </span>
        {t("design:assets.sticker")}
        <Icon name="download" size="sm" />
      </a>
    </section>
  )
}
