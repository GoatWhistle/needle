import { useState } from "react"
import styles from "./catalog-cover.module.css"

const covers = import.meta.glob<string>("./covers/**/*.webp", {
  eager: true,
  import: "default",
  query: "?url&no-inline",
})

function imageUrl(url: string | null) {
  if (!url || !/^https?:\/\//i.test(url)) return undefined
  const key =
    URL.canParse(url) &&
    new URL(url).hostname === "img.softline.com" &&
    url.split("/").slice(-3).join("~")
  return (key && covers[`./covers/${key[0]}/${key[1]}/${key}.webp`]) || url
}

export function CatalogCover({
  url,
  vendor,
  eager = false,
}: {
  readonly url: string | null
  readonly vendor: string
  readonly eager?: boolean
}) {
  const src = imageUrl(url)
  const [failed, setFailed] = useState<string>()
  return (
    <span className={styles.cover} aria-hidden="true">
      {src && failed !== src ? (
        <img
          src={src}
          alt=""
          width={168}
          height={168}
          loading={eager ? "eager" : "lazy"}
          onError={() => setFailed(src)}
        />
      ) : (
        <span className={styles.initials}>
          {vendor
            .replace(/[^\p{L}\p{N} ]/gu, "")
            .trim()
            .slice(0, 2)
            .toLocaleUpperCase()}
        </span>
      )}
    </span>
  )
}
