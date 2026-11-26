import { useQuery } from "@tanstack/react-query"
import { useId } from "react"
import { api, type components, unwrap } from "@/shared/api"
import { useTranslation } from "@/shared/i18n"
import { setModelPreference, useModelPreference } from "@/shared/model-preference"
import { Button, Switch } from "@/shared/ui"
import styles from "./model-mode-switch.module.css"

function statusLabel(
  mode: components["schemas"]["ModelStatus"]["mode"] | undefined,
  enabled: boolean,
  failed: boolean,
) {
  if (failed) return "common:model.statusError"
  if (!mode) return "common:model.checking"
  if (mode === "rules") return "common:model.unavailable"
  if (!enabled) return "common:model.rules"
  return mode === "cache_only" ? "common:model.cached" : "common:model.live"
}

export function ModelModeSwitch() {
  const { t } = useTranslation()
  const enabled = useModelPreference()
  const hint = useId()
  const status = useQuery({
    queryKey: ["model-status"],
    queryFn: ({ signal }) => unwrap(api.GET("/api/v1/model-status", { signal })),
    refetchOnWindowFocus: "always",
  })
  const mode = status.data?.mode
  const description = statusLabel(mode, enabled, status.isError)
  return (
    <div className={styles.control}>
      <Switch
        aria-label={t("common:model.label")}
        label={
          <span className={styles.label}>
            <span>{t("common:model.label")}</span>
            <span className={styles.hint} id={hint}>
              {t(description)}
            </span>
          </span>
        }
        aria-describedby={hint}
        checked={enabled && mode !== "rules"}
        disabled={mode === "rules"}
        onChange={(event) => setModelPreference(event.currentTarget.checked)}
      />
      {status.isError && (
        <Button size="compact" variant="ghost" icon="retry" onClick={() => void status.refetch()}>
          {t("common:action.retry")}
        </Button>
      )}
    </div>
  )
}
