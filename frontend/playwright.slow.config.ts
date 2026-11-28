import { defineConfig } from "@playwright/test"
import base from "./playwright.config"

export default defineConfig({ ...base, timeout: 240000, expect: { timeout: 60000 } })
