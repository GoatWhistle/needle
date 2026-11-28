const latinWords = /^[a-z0-9 .+-]+$/

export function platformName(value: string) {
  if (!latinWords.test(value)) return value
  return value.replace(
    /(^|[\s-])([a-z])/g,
    (_match, edge: string, letter: string) => `${edge}${letter.toUpperCase()}`,
  )
}
