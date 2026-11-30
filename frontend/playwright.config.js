// Tests de l'interface (Playwright, D-035). Prérequis : API sur le port 8000 et interface sur CG_URL (5174 par défaut).
// Navigateur : Microsoft Edge installé (canal « msedge ») ; CG_NAVIGATEUR=chrome pour Google Chrome.
import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  testMatch: /.*\.spec\.js/,
  timeout: 60_000,
  use: { baseURL: process.env.CG_URL || 'http://localhost:5174', channel: process.env.CG_NAVIGATEUR || 'msedge', viewport: { width: 1440, height: 900 } },
  reporter: 'list',
})
