import { createStoredFlag } from "../hooks/stored-flag"

const preference = createStoredFlag("needle.use-model", true)

export const setModelPreference = preference.set
export const useModelPreference = preference.use
