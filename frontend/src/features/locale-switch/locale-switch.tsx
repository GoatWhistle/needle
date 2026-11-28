import { LOCALES, type Locale, useLocale, useTranslation } from "@/shared/i18n"
import { usePreferenceTransition } from "@/shared/motion"
import { Button, Segmented, type SegmentedOption } from "@/shared/ui"

interface LocaleSwitchProps {
  readonly compact?: boolean
  readonly labelled?: boolean
}

export function LocaleSwitch({ compact = false, labelled = false }: LocaleSwitchProps) {
  const { t } = useTranslation()
  const { locale, setLocale } = useLocale()
  const transition = usePreferenceTransition("locale")
  if (compact) {
    const next = locale === "ru" ? "en" : "ru"
    const action = t(`common:language.change.${next}`)
    return (
      <Button
        variant="ghost"
        size="compact"
        aria-label={action}
        title={action}
        onPointerDownCapture={transition.onPointerDownCapture}
        onKeyDownCapture={transition.onKeyDownCapture}
        onClick={() => transition.run(() => setLocale(next))}
      >
        {labelled ? action : <span lang={next}>{t(`common:language.short.${next}`)}</span>}
      </Button>
    )
  }
  const options: SegmentedOption<Locale>[] = LOCALES.map((value) => ({
    value,
    label: t(`common:language.${value}`),
    short: t(`common:language.short.${value}`),
  }))
  return (
    <div
      onPointerDownCapture={transition.onPointerDownCapture}
      onKeyDownCapture={transition.onKeyDownCapture}
    >
      <Segmented
        label={t("common:language.legend")}
        options={options}
        value={locale}
        display="short"
        onChange={(next) => transition.run(() => setLocale(next))}
      />
    </div>
  )
}
