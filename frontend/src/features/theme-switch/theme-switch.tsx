import { useTranslation } from "@/shared/i18n"
import { usePreferenceTransition } from "@/shared/motion"
import { THEMES, type Theme, useTheme } from "@/shared/theme"
import { Button, Icon, type IconName, Segmented, type SegmentedOption } from "@/shared/ui"

const THEME_ICON: Readonly<Record<Theme, IconName>> = {
  light: "theme-light",
  dark: "theme-dark",
}

interface ThemeSwitchProps {
  readonly compact?: boolean
  readonly labelled?: boolean
}

export function ThemeSwitch({ compact = false, labelled = false }: ThemeSwitchProps) {
  const { t } = useTranslation()
  const { theme, setTheme } = useTheme()
  const transition = usePreferenceTransition("theme")
  if (compact) {
    const next = theme === "light" ? "dark" : "light"
    const action = t(`common:theme.${next}`)
    return (
      <Button
        variant="ghost"
        size="compact"
        aria-label={action}
        title={action}
        onPointerDownCapture={transition.onPointerDownCapture}
        onKeyDownCapture={transition.onKeyDownCapture}
        onClick={() => transition.run(() => setTheme(next))}
      >
        <Icon name={THEME_ICON[next]} size="sm" />
        {labelled && action}
      </Button>
    )
  }
  const options: SegmentedOption<Theme>[] = THEMES.map((value) => ({
    value,
    label: t(`common:theme.${value}`),
    icon: THEME_ICON[value],
  }))
  return (
    <div
      onPointerDownCapture={transition.onPointerDownCapture}
      onKeyDownCapture={transition.onKeyDownCapture}
    >
      <Segmented
        label={t("common:theme.legend")}
        options={options}
        value={theme}
        display="icon"
        onChange={(next) => transition.run(() => setTheme(next))}
      />
    </div>
  )
}
