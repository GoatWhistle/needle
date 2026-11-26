import { hasDemoStorefront } from "@/features/commerce-preview"
import { useMediaQuery } from "@/shared/hooks"
import { useDocumentTitle, useTranslation } from "@/shared/i18n"
import { ScrollArea } from "@/shared/ui"
import { AssetExamples } from "./assets/asset-examples"
import { BehaviorExamples } from "./behavior-examples"
import { ButtonExamples } from "./button-examples"
import { ColorExamples } from "./color-examples"
import { CommerceExample } from "./commerce-example"
import { ComponentExamples } from "./component-examples"
import { CatalogueCover } from "./cover/catalogue-cover"
import { useChapterArrival } from "./cover/use-chapter-arrival"
import { useCurrentChapter } from "./cover/use-current-chapter"
import styles from "./design-system-page.module.css"
import { Measurements } from "./measurements"
import { ResponsiveStudy } from "./responsive/responsive-study"
import { Study } from "./study"
import { TokenLibrary } from "./tokens/token-library"
import { IconExamples, TypeExamples } from "./type-icons"

const CHAPTERS = [
  "color",
  "type",
  "layout",
  "responsive",
  "icons",
  "buttons",
  "forms",
  "feedback",
  "overlays",
  "motion",
  "browser",
  "commerce",
  "assets",
  "tokens",
] as const

export function DesignSystemPage() {
  const { t } = useTranslation()
  const desktopNav = useMediaQuery("(min-width: 64rem)")
  const current = useCurrentChapter(CHAPTERS)
  useChapterArrival(CHAPTERS)
  useDocumentTitle(t("design:title"))
  return (
    <div className={styles.layout}>
      <nav className={styles.navigation} aria-label={t("design:chapters.navigation")}>
        <ScrollArea
          axis={desktopNav ? "block" : "inline"}
          className={styles.chapterScroll}
          label={t("design:chapters.navigation")}
        >
          <ul className={styles.index}>
            {CHAPTERS.filter((id) => id !== "commerce" || hasDemoStorefront).map((id) => (
              <li key={id} data-group-start={id === "buttons" || id === "motion"}>
                <a href={`#${id}`} aria-current={id === current ? "location" : undefined}>
                  {t(`design:chapters.${id}`)}
                </a>
              </li>
            ))}
          </ul>
        </ScrollArea>
      </nav>
      <div className={styles.content}>
        <CatalogueCover />
        <ColorExamples />
        <TypeExamples />
        <Measurements />
        <ResponsiveStudy />
        <IconExamples />
        <ButtonExamples />
        <ComponentExamples />
        <BehaviorExamples />
        {hasDemoStorefront ? <CommerceExample /> : null}
        <Study id="assets" title={t("design:chapters.assets")}>
          <AssetExamples />
        </Study>
        <TokenLibrary />
      </div>
    </div>
  )
}
