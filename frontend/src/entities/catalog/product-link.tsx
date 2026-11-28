import type { ReactNode } from "react"
import { Link } from "react-router"
import styles from "./product-link.module.css"

export interface ProductDestination {
  readonly to: string
  readonly onOpen?: (() => void) | undefined
}

export function ProductLink({
  destination,
  children,
}: {
  readonly destination: ProductDestination
  readonly children: ReactNode
}) {
  const external = /^https?:\/\//i.test(destination.to)
  if (!external && !destination.to.startsWith("/")) return children
  return (
    <Link
      className={styles.link}
      to={destination.to}
      viewTransition={!external}
      target={external ? "_blank" : undefined}
      rel={external ? "noreferrer" : undefined}
      onClick={destination.onOpen}
      onAuxClick={destination.onOpen}
      lang="ru"
    >
      {children}
    </Link>
  )
}
