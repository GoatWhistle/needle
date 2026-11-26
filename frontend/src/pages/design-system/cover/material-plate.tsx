import { useRef, useState } from "react"
import { useTranslation } from "@/shared/i18n"
import { useInputModality } from "@/shared/motion"
import { Button, Icon, RadioGroup, Segmented } from "@/shared/ui"
import { DiscObject } from "./disc-object"
import styles from "./material-plate.module.css"

type View = "object" | "full" | "detail"
const AREAS = ["label", "recording", "rim"] as const
type Area = (typeof AREAS)[number]

export function MaterialPlate() {
  const { t } = useTranslation()
  const [view, setView] = useState<View>("object")
  const [expanded, setExpanded] = useState(true)
  const model = useRef<HTMLElement>(null)
  const [area, setArea] = useState<Area>("recording")
  const input = useInputModality()
  return (
    <figure
      className={styles.figure}
      data-area={area}
      data-detail={view === "detail"}
      data-instant={input.instant}
      onKeyDownCapture={input.onKeyDown}
      onPointerDownCapture={input.onPointerDown}
      aria-label={t("design:cover.subject")}
    >
      {view === "object" ? (
        <DiscObject expanded={expanded} model={model} />
      ) : (
        <>
          <div className={styles.photo}>
            <div className={styles.mount}>
              <img
                src="/design/optical-disc.webp"
                alt={t("design:cover.alt")}
                width={1200}
                height={800}
                fetchPriority="high"
              />
              <div className={styles.measure}>
                <span>
                  {view === "full"
                    ? t("design:cover.format")
                    : area === "recording"
                      ? t("design:cover.track")
                      : t(`design:cover.${area}`)}
                </span>
              </div>
            </div>
          </div>
          <div className={styles.slide} aria-hidden="true">
            <div className={styles.loupe} />
            <div className={styles.loupeCaption}>
              <Icon name="zoom-in" size="sm" />
              <span>{t("design:cover.loupe")}</span>
            </div>
          </div>
        </>
      )}
      <figcaption className={styles.legend}>
        <div className={styles.subject}>
          <strong>{t("design:cover.subject")}</strong>
          <Segmented<View>
            label={t("design:cover.framing")}
            value={view}
            options={[
              { value: "object", label: t("design:inspector.model") },
              { value: "full", label: t("design:cover.full") },
              { value: "detail", label: t("design:cover.detail") },
            ]}
            onChange={setView}
          />
        </div>
        {view === "object" ? (
          <div className={styles.tools}>
            <p>{t("design:inspector.materials")}</p>
            <div className={styles.actions}>
              <Button
                variant="secondary"
                size="compact"
                icon="layers"
                onClick={() => setExpanded(!expanded)}
              >
                {t(expanded ? "design:inspector.assemble" : "design:inspector.explode")}
              </Button>
              <Button
                variant="ghost"
                size="compact"
                icon="refresh"
                onClick={() => model.current?.dispatchEvent(new Event("needle:rotate"))}
              >
                {t("design:inspector.rotate")}
              </Button>
            </div>
          </div>
        ) : (
          <div className={styles.samples}>
            <p>{t("design:cover.areas")}</p>
            <RadioGroup<Area>
              label={t("design:cover.areas")}
              value={area}
              onChange={setArea}
              options={AREAS.map((sample) => ({
                value: sample,
                label: t(`design:cover.${sample}`),
                content: <span className={styles.swatch} data-area={sample} aria-hidden="true" />,
              }))}
            />
          </div>
        )}
      </figcaption>
    </figure>
  )
}
