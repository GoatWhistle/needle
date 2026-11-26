import { clsx } from "clsx"
import type { ButtonHTMLAttributes } from "react"
import { Button } from "../button/button"
import styles from "./close-button.module.css"

export interface CloseButtonProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children" | "aria-label" | "type"> {
  readonly label: string
}

export function CloseButton({ label, className, ...props }: CloseButtonProps) {
  return (
    <Button
      {...props}
      icon="close"
      variant="ghost"
      aria-label={label}
      title={label}
      className={clsx(styles.close, className)}
    >
      <span className="visually-hidden">{label}</span>
    </Button>
  )
}
