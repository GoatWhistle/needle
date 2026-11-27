import type { ReactNode } from "react"
import { useErrorText, useTranslation } from "@/shared/i18n"
import { useLoadingIndicator } from "@/shared/motion"
import { ErrorState, Skeleton } from "@/shared/ui"
import styles from "./report-content.module.css"

interface ReportContentProps<T> {
  readonly result: {
    readonly data: T | undefined
    readonly error: Error | null
    readonly isError: boolean
    readonly isFetching: boolean
    readonly refetch: () => unknown
  }
  readonly children: (data: T) => ReactNode
}

export function ReportContent<T>({ result, children }: ReportContentProps<T>) {
  const { t } = useTranslation()
  const errorText = useErrorText()
  const { data, error, isError, isFetching, refetch } = result
  const indicator = useLoadingIndicator({
    pending: isFetching && !isError,
    hasData: data !== undefined,
  })
  const showError = isError
  const loading = !showError && (data === undefined || indicator === "skeleton")

  if (loading) {
    return (
      <div className={styles.placeholder} role="status" aria-label={t("staff:loading")}>
        {indicator === "skeleton" ? <Skeleton lines={3} /> : null}
      </div>
    )
  }

  if (showError) {
    return (
      <ErrorState
        title={errorText(error)}
        onRetry={() => void refetch()}
        retryPending={isFetching}
      />
    )
  }

  return (
    <div
      className={styles.content}
      aria-busy={isFetching}
      data-stale={indicator === "stale" || indicator === "spinner"}
    >
      {data === undefined ? null : children(data)}
    </div>
  )
}
