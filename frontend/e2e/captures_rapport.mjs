// Captures supplémentaires pour le rapport → docs/rapport/images/ (gardées en local, jamais commitées).
// Export JSON et PDF d'un contrat, comparaison V1/V2, onglet Hypothèse (NLI), gestion des utilisateurs.
// La liste des documents à gauche est masquée (elle peut contenir des titres de documents personnels).
// Lancement : node e2e/captures_rapport.mjs   (interface sur CG_URL, API sur le port 8000 ; comptes de démonstration)
// Le PDF exporté est enregistré dans CG_PDF_EXPORT (hors du dépôt) puis converti en image par un script Python.
import { chromium } from '@playwright/test'
import { mkdirSync, writeFileSync } from 'fs'
import { seConnecter } from './comptes.mjs'

const BASE = process.env.CG_URL || 'http://localhost:5174'
const SORTIE = new URL('../../docs/rapport/images/', import.meta.url).pathname
const PDF_EXPORT = process.env.CG_PDF_EXPORT
const CONTRAT_V1 = 514 // QT Imaging — NXC · Distribution (V1), corpus personnel (D-034), contrat de l'analyste
mkdirSync(SORTIE, { recursive: true })

// Masque la barre latérale (liste des documents) et donne toute la largeur à la zone principale.
async function masquerListe(page) {
  await page.addStyleTag({ content: 'aside { display: none !important; } .grid-cols-\\[290px_1fr\\] { grid-template-columns: 1fr !important; }' })
  await page.waitForTimeout(300)
}

async function ouvrir(page, nom) {
  await page.getByRole('button', { name: new RegExp(nom.replace(/[()]/g, '\\$&')) }).first().click()
  await page.getByRole('tab', { name: 'Synthèse' }).waitFor()
}

async function capturer(page, nom) {
  await page.evaluate(() => { document.querySelector('main')?.scrollTo(0, 0) })
  await page.waitForTimeout(500)
  await page.screenshot({ path: `${SORTIE}${nom}.png` })
  console.log('capture', nom)
}

const navigateur = await chromium.launch({ channel: process.env.CG_NAVIGATEUR || 'msedge' })
const page = await navigateur.newPage({ viewport: { width: 1440, height: 900 } })

// 1. Analyste : bloc d'export, export JSON, export PDF, comparaison V1/V2, hypothèse.
await seConnecter(page, 'analyste', BASE)
await page.getByText('Importer un contrat').first().waitFor()
await ouvrir(page, 'QT Imaging — NXC · Distribution (V1)')
await masquerListe(page)
await page.getByText('Exporter le rapport').scrollIntoViewIfNeeded()
await page.waitForTimeout(800)
await page.screenshot({ path: `${SORTIE}05_export_boutons.png` })
console.log('capture 05_export_boutons')

const json = await page.request.get(`${BASE}/api/contrats/${CONTRAT_V1}/rapport.json`)
if (!json.ok()) throw new Error(`export JSON : ${json.status()}`)
const pdf = await page.request.get(`${BASE}/api/contrats/${CONTRAT_V1}/rapport.pdf`)
if (!pdf.ok()) throw new Error(`export PDF : ${pdf.status()}`)
if (PDF_EXPORT) writeFileSync(PDF_EXPORT, await pdf.body())
// Affichage du JSON exporté dans un onglet (mise en forme lisible, 4 000 premiers caractères).
const apercu = await navigateur.newPage({ viewport: { width: 1440, height: 900 } })
const texte = JSON.stringify(await json.json(), null, 2)
await apercu.setContent(`<pre style="font: 13px/1.45 Menlo, monospace; margin: 24px; white-space: pre-wrap;">${
  texte.slice(0, 4000).replace(/&/g, '&amp;').replace(/</g, '&lt;')}\n…</pre>`)
await apercu.screenshot({ path: `${SORTIE}05_export_json.png` })
console.log('capture 05_export_json')
await apercu.close()

// La liste est masquée : on recharge la page (elle réapparaît) pour choisir la version 2.
await page.reload()
await page.getByText('Importer un contrat').first().waitFor()
await ouvrir(page, 'QT Imaging — NXC · Distribution (V2)')
await page.getByRole('tab', { name: 'Comparer' }).click()
await masquerListe(page)
await page.getByRole('button', { name: 'Comparer', exact: true }).click()
await page.getByText('Résumé par famille').waitFor({ timeout: 60000 })
await page.getByRole('row', { name: /Durée/ }).click()
await page.waitForTimeout(800)
await capturer(page, '05_comparer_v1_v2')

await page.reload()
await page.getByText('Importer un contrat').first().waitFor()
await ouvrir(page, 'QT Imaging — NXC · Distribution (V1)')
await masquerListe(page)
await page.getByRole('tab', { name: 'Hypothèse' }).click()
await page.getByRole('button', { name: 'Some obligations of Agreement may survive termination of Agreement.' }).click()
await page.getByText(/Le contrat implique|Le contrat contredit|Non mentionné/).waitFor({ timeout: 60000 })
await capturer(page, '05_hypothese_nli')

// 2. Administrateur : gestion des utilisateurs (aucune liste de documents dans cet espace).
await page.context().clearCookies()
await seConnecter(page, 'administrateur', BASE)
await page.getByRole('tab', { name: 'Utilisateurs' }).click()
await page.getByText('Créer un compte').first().waitFor({ timeout: 30000 })
await masquerListe(page)
await page.waitForTimeout(800)
await capturer(page, '05_utilisateurs')
await navigateur.close()
