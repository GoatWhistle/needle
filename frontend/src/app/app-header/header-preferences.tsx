import { LocaleSwitch } from "@/features/locale-switch"
import { ThemeSwitch } from "@/features/theme-switch"
import styles from "./header-preferences.module.css"

export function HeaderPreferences() {
  return (
    <div className={styles.preferences} data-preferences>
      <LocaleSwitch compact />
      <ThemeSwitch compact />
    </div>
  )
}
