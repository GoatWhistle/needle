import { clsx } from "clsx"
import { type ReactNode, useEffect, useId, useRef } from "react"
import { usePresence } from "../../../motion"
import { CloseButton } from "../../primitives/close-button/close-button"
import styles from "./dialog.module.css"
import { containDialogFocus } from "./dialog-focus"

export interface DialogProps {
  readonly open: boolean
  readonly onOpenChange: (open: boolean) => void
  readonly title: ReactNode
  readonly description?: ReactNode
  readonly closeLabel: string
  readonly children: ReactNode
  readonly actions?: ReactNode
  readonly className?: string
  readonly presentation?: "dialog" | "sheet"
  readonly dismissOnBackdrop?: boolean
}

export function Dialog({
  open,
  onOpenChange,
  title,
  description,
  closeLabel,
  children,
  actions,
  className,
  presentation = "dialog",
  dismissOnBackdrop = true,
}: DialogProps) {
  const presence = usePresence(open)
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleRef = useRef<HTMLHeadingElement>(null)
  const titleId = useId()
  const descriptionId = useId()
  useEffect(() => {
    if (!presence.mounted) return
    const dialog = dialogRef.current
    const previousFocus = document.activeElement
    if (!dialog) return
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = "hidden"
    dialog.showModal()
    titleRef.current?.focus()
    return () => {
      dialog.close()
      document.body.style.overflow = previousOverflow
      if (previousFocus instanceof HTMLElement && previousFocus.isConnected) previousFocus.focus()
    }
  }, [presence.mounted])
  if (!presence.mounted) return null
  return (
    <dialog
      ref={dialogRef}
      className={clsx(styles.dialog, presentation === "sheet" && styles.sheet, className)}
      aria-labelledby={titleId}
      aria-describedby={description ? descriptionId : undefined}
      aria-modal="true"
      data-state={presence.state}
      data-motion="fade"
      onAnimationEnd={presence.onAnimationEnd}
      onKeyDown={containDialogFocus}
      onCancel={(event) => {
        event.preventDefault()
        onOpenChange(false)
      }}
      onPointerUp={(event) => {
        if (dismissOnBackdrop && event.target === event.currentTarget) {
          const bounds = event.currentTarget.getBoundingClientRect()
          if (
            event.clientX < bounds.left ||
            event.clientX > bounds.right ||
            event.clientY < bounds.top ||
            event.clientY > bounds.bottom
          )
            onOpenChange(false)
        }
      }}
    >
      <header className={styles.header}>
        <div className={styles.heading}>
          <h2 ref={titleRef} id={titleId} tabIndex={-1} className={styles.title}>
            {title}
          </h2>
          {description ? (
            <p id={descriptionId} className={styles.description}>
              {description}
            </p>
          ) : null}
        </div>
        <CloseButton label={closeLabel} onClick={() => onOpenChange(false)} />
      </header>
      <div className={styles.body}>{children}</div>
      {actions ? <footer className={styles.actions}>{actions}</footer> : null}
    </dialog>
  )
}

export type SheetProps = Omit<DialogProps, "presentation">

export function Sheet(props: SheetProps) {
  return <Dialog {...props} presentation="sheet" />
}
