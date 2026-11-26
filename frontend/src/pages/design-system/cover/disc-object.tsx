import { createElement, type RefObject } from "react"
import { useTranslation } from "@/shared/i18n"
import styles from "./disc-object.module.css"

interface DiscObjectProps {
  readonly expanded: boolean
  readonly model: RefObject<HTMLElement | null>
}

export function DiscObject({ expanded, model }: DiscObjectProps) {
  const { t } = useTranslation()
  return (
    <div className={styles.studio}>
      <script type="module" src="/design/inspector/disc.js" async />
      <img
        className={styles.fallback}
        src="/design/optical-disc.webp"
        alt={t("design:cover.alt")}
      />
      {createElement("needle-disc", {
        ref: model,
        className: styles.model,
        diameter: "120",
        exploded: String(expanded),
        tabIndex: 0,
        role: "group",
        "aria-label": t("design:inspector.access"),
        "label-hub": t("design:inspector.hub"),
        "label-mesh": t("design:inspector.mesh"),
        "label-base": t("design:inspector.base"),
      })}
      <div className={styles.key} aria-hidden="true">
        <span>{t("design:cover.format")}</span>
        <span className={styles.gesture}>{t("design:inspector.gesture")}</span>
      </div>
    </div>
  )
}
