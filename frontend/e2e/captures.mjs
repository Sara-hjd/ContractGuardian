// Captures de chaque écran avec le contrat QT Imaging (id 514) → docs/captures/ (gardé en local, D-035).
// Lancement : node e2e/captures.mjs [écran…]   (interface sur http://localhost:5174, API sur le port 8000)
import { chromium } from '@playwright/test'
import { mkdirSync } from 'fs'

const BASE = process.env.CG_URL || 'http://localhost:5174'
const SORTIE = new URL('../../docs/captures/', import.meta.url).pathname
const CONTRAT = 'QT Imaging — NXC · Distribution (V1)'
mkdirSync(SORTIE, { recursive: true })

async function ouvrirContrat(page) {
  await page.getByRole('button', { name: new RegExp(CONTRAT.replace(/[()]/g, '\\$&')) }).first().click()
  await page.getByRole('tab', { name: 'Synthèse' }).waitFor()
}

const ECRANS = {
  accueil: async () => {},
  synthese: async (page) => { await ouvrirContrat(page); await page.waitForTimeout(1500) },
  document: async (page) => {
    await ouvrirContrat(page); await page.getByRole('tab', { name: 'Document' }).click()
    await page.getByRole('button', { name: 'Page 8' }).click(); await page.waitForTimeout(1500)
    await page.getByRole('button', { name: /Résiliation, page 8/ }).first().click(); await page.waitForTimeout(1500)
  },
  clauses: async (page) => { await ouvrirContrat(page); await page.getByRole('tab', { name: 'Clauses' }).click(); await page.waitForTimeout(1200) },
  alertes: async (page) => { await ouvrirContrat(page); await page.getByRole('tab', { name: 'Alertes' }).click(); await page.waitForTimeout(6000) },
  questions: async (page) => {
    await ouvrirContrat(page); await page.getByRole('tab', { name: 'Questions' }).click()
    await page.getByRole('button', { name: 'What is the term of the agreement and when does it expire?' }).click()
    await page.getByText('Passage cité').first().waitFor({ timeout: 30000 })
    await page.getByRole('radio', { name: /Réponse rédigée/ }).click()
    await page.getByLabel('Votre question').fill('Does the agreement include a liquidated damages clause?')
    await page.getByRole('button', { name: 'Demander' }).click()
    await page.getByText(/Pas de réponse fiable|Passage cité/).nth(1).waitFor({ timeout: 120000 })
  },
  hypothese: async (page) => {
    await ouvrirContrat(page); await page.getByRole('tab', { name: 'Hypothèse' }).click()
    await page.getByRole('button', { name: 'Some obligations of Agreement may survive termination of Agreement.' }).click()
    await page.getByText(/Le contrat implique|Le contrat contredit|Non mentionné/).waitFor({ timeout: 60000 })
  },
  comparer: async (page) => {
    // La comparaison se lance depuis la version 2 (contrat 515) avec la version 1 (contrat 514).
    await page.getByRole('button', { name: /QT Imaging — NXC · Distribution \(V2\)/ }).first().click()
    await page.getByRole('tab', { name: 'Comparer' }).click()
    await page.getByRole('button', { name: 'Comparer', exact: true }).click()
    await page.getByText('Résumé par famille').waitFor({ timeout: 60000 })
    await page.getByRole('row', { name: /Durée/ }).click(); await page.waitForTimeout(800)
  },
  historique: async (page) => { await ouvrirContrat(page); await page.getByRole('tab', { name: 'Historique' }).click(); await page.waitForTimeout(1200) },
}

const demandes = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(ECRANS)
const navigateur = await chromium.launch({ channel: process.env.CG_NAVIGATEUR || 'msedge' })
const page = await navigateur.newPage({ viewport: { width: 1440, height: 900 } })
for (const nom of demandes) {
  await page.goto(BASE)
  await page.getByText('Importer un contrat').first().waitFor()
  await page.waitForLoadState('networkidle')
  await ECRANS[nom](page)
  // Playwright fait défiler la page vers l'élément cliqué : on remet la zone principale en haut avant la capture.
  await page.evaluate(() => document.querySelector('main')?.scrollTo(0, 0))
  await page.waitForTimeout(600)
  await page.screenshot({ path: `${SORTIE}${nom}.png` })
  console.log('capture', nom)
}
await navigateur.close()
