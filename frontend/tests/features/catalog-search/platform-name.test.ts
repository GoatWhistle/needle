import { expect, it } from "vitest"
import { platformName } from "@/features/catalog-search/platform-name"

it("capitalizes lowercase latin platform words and keeps other spellings unchanged", () => {
  expect(platformName("linux")).toBe("Linux")
  expect(platformName("astra linux")).toBe("Astra Linux")
  expect(platformName("red hat")).toBe("Red Hat")
  expect(platformName("ALT Linux SP")).toBe("ALT Linux SP")
})
