import { useState } from "react"
import { useLocale, useTranslation } from "@/shared/i18n"
import { useTheme } from "@/shared/theme"
import { Icon, SectionHeader, Segmented } from "@/shared/ui"
import styles from "./asset-examples.module.css"
import { BrandSpecimen } from "./brand-specimen"

const FORMATS = {
  og: { width: 1200, height: 630, label: "design:assets.og" },
  square: { width: 1200, height: 1200, label: "design:assets.square" },
  story: { width: 1080, height: 1920, label: "design:assets.story" },
} as const

type Format = keyof typeof FORMATS

const APP_FILES = [
  { key: "apple", file: "/apple-touch-icon.png", size: 180 },
  { key: "app", file: "/icons/icon-512.png", size: 512 },
  { key: "maskable", file: "/icons/icon-maskable-512.png", size: 512 },
] as const

export function AssetExamples() {
  const { t } = useTranslation()
  const { locale } = useLocale()
  const { theme } = useTheme()
  const [format, setFormat] = useState<Format>("og")
  const selected = FORMATS[format]
  const social = `/social/${format}-${locale}-${theme}.png`
  const formatLabel = t(selected.label)
  return (
    <div className={styles.chapter}>
      <BrandSpecimen />
      <div className={styles.browser}>
        <SectionHeader
          as="h3"
          id="browser-assets"
          title={t("design:assets.browser")}
          description={t("design:assets.browserHint")}
        />
        <div className={styles.sizes}>
          {[16, 24, 32, 48, 64].map((size) => (
            <figure className={styles.glyph} key={size}>
              <span className={styles.glyphStage}>
                <img src="/favicon.svg" alt="" width={size} height={size} />
              </span>
              <figcaption>{t("design:assets.pixels", { size })}</figcaption>
            </figure>
          ))}
        </div>
        <div className={styles.links}>
          <a href="/favicon.svg" target="_blank" rel="noreferrer">
            <Icon name="external-link" size="sm" />
            {t("design:assets.openSvg")}
          </a>
          <a href={`/brand/micro-${theme}.svg`} download>
            <Icon name="download" size="sm" />
            {t("design:assets.micro")}
          </a>
          <a href="/favicon.ico" download>
            <Icon name="download" size="sm" />
            {t("design:assets.openIco")}
          </a>
        </div>
      </div>
      <div className={styles.appSection}>
        <SectionHeader
          as="h3"
          id="app-assets"
          title={t("design:assets.apps")}
          description={t("design:assets.appsHint")}
        />
        <div className={styles.appGrid}>
          {APP_FILES.map((asset) => (
            <figure className={styles.appFigure} key={asset.key}>
              <div className={styles.appStage}>
                <img
                  src={asset.file}
                  alt=""
                  width={asset.size}
                  height={asset.size}
                  loading="lazy"
                  className={asset.key === "maskable" ? styles.maskable : styles.appImage}
                />
              </div>
              <figcaption>
                <a href={asset.file} download>
                  <Icon name="download" size="sm" />
                  {t(`design:assets.${asset.key}`)}
                </a>
                <span>
                  {t("design:assets.dimensions", { width: asset.size, height: asset.size })}
                </span>
                {asset.key === "app" ? (
                  <a href="/icons/icon-192.png" download>
                    <Icon name="download" size="sm" />
                    {t("design:assets.pixels", { size: 192 })}
                  </a>
                ) : null}
              </figcaption>
            </figure>
          ))}
        </div>
        <div className={styles.manifest}>
          <a href="/site.webmanifest" target="_blank" rel="noreferrer">
            <Icon name="external-link" size="sm" />
            {t("design:assets.manifest")}
          </a>
          <p>{t("design:assets.manifestHint")}</p>
        </div>
      </div>
      <div className={styles.socialSection}>
        <SectionHeader
          as="h3"
          id="social-assets"
          title={t("design:assets.social")}
          description={t("design:assets.socialHint")}
        />
        <Segmented
          label={t("design:assets.format")}
          value={format}
          onChange={setFormat}
          options={Object.entries(FORMATS).map(([value, entry]) => ({
            value: value as Format,
            label: t(entry.label),
          }))}
        />
        <figure className={styles.socialFigure}>
          <div className={styles.socialStage} data-format={format}>
            <img
              src={social}
              alt={t("design:assets.socialAlt", { format: formatLabel })}
              width={selected.width}
              height={selected.height}
              loading="lazy"
            />
          </div>
          <figcaption className={styles.socialCaption}>
            <span>{t("design:assets.dimensions", selected)}</span>
            <div className={styles.links}>
              <a href={social} target="_blank" rel="noreferrer">
                <Icon name="external-link" size="sm" />
                {t("design:assets.open")}
              </a>
              <a href={social} download>
                <Icon name="download" size="sm" />
                {t("design:assets.download")}
              </a>
            </div>
          </figcaption>
        </figure>
      </div>
      <div className={styles.readmeSection}>
        <SectionHeader
          as="h3"
          id="readme-assets"
          title={t("design:assets.readme")}
          description={t("design:assets.readmeHint")}
        />
        <div className={styles.readmePreview}>
          <img
            src={`/brand/lockup-${theme}.svg`}
            alt={t("common:app.name")}
            width={427}
            height={98}
          />
          <p>{t("design:assets.readmePromise")}</p>
        </div>
      </div>
    </div>
  )
}
