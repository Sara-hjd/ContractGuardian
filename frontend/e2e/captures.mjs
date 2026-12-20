// Captures de chaque écran avec le contrat QT Imaging (id 514) → docs/captures/ (gardé en local, D-035).
// Lancement : node e2e/captures.mjs [écran…]   (interface sur http://localhost:5174, API sur le port 8000)
// D-036 : chaque capture se fait avec le compte de démonstration du rôle concerné (mots de passe lus dans .env).
import { chromium } from '@playwright/test'
import { mkdirSync } from 'fs'
import { seConnecter } from './comptes.mjs'

const BASE = process.env.CG_URL || 'http://localhost:5174'
const SORTIE = new URL('../../docs/captures/', import.meta.url).pathname
const CONTRAT = 'QT Imaging — NXC · Distribution (V1)'
mkdirSync(SORTIE, { recursive: true })

async function ouvrirContrat(page) {
  await page.getByRole('button', { name: new RegExp(CONTRAT.replace(/[()]/g, '\\$&')) }).first().click()
  await page.getByRole('tab', { name: 'Synthèse' }).waitFor()
}

const ECRANS = {
  connexion: async () => {},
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
  // D-036 : relecteur (contrats de l'équipe, revue) et tableau de bord administrateur (5 sections).
  relecteur_alertes: async (page) => { await ouvrirContrat(page); await page.getByRole('tab', { name: 'Alertes' }).click(); await page.waitForTimeout(6000) },
  // D-037 : « Fonctionnalités et métriques » remplace « Qualité des modèles » ; une capture par page.
  admin_fonctionnalites: async (page) => admin(page, 'Fonctionnalités et métriques', 'Chaque fonctionnalité face au référentiel'),
  ...Object.fromEntries(['F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7'].map((f) => [`admin_${f.toLowerCase()}`, async (page) => {
    await admin(page, 'Fonctionnalités et métriques', 'Chaque fonctionnalité face au référentiel')
    await page.getByRole('tab', { name: new RegExp(`^${f} · `) }).click()
    await page.getByText('Essais d’entraînement et meilleur résultat').waitFor({ timeout: 30000 })
    await page.waitForTimeout(1200)
  }])),
  admin_gel: async (page) => admin(page, 'Registre du gel', 'Modèles figés'),
  admin_utilisation: async (page) => admin(page, 'Utilisation', 'Activité par jour'),
  admin_utilisateurs: async (page) => admin(page, 'Utilisateurs', 'Créer un compte'),
  admin_journal: async (page) => admin(page, 'Journal et santé', 'Dernières traces'),
}

async function admin(page, section, repere) {
  await page.getByRole('tab', { name: section }).click()
  await page.getByText(repere).first().waitFor({ timeout: 30000 })
  await page.waitForTimeout(800)
}

// Rôle de chaque capture : l'analyste pour les écrans de lecture (contrats de démonstration), sinon le rôle nommé.
const role = (nom) => (nom === 'connexion' ? null : nom.startsWith('admin_') ? 'administrateur' : nom.startsWith('relecteur_') ? 'relecteur' : 'analyste')

const demandes = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(ECRANS)
const navigateur = await chromium.launch({ channel: process.env.CG_NAVIGATEUR || 'msedge' })
const page = await navigateur.newPage({ viewport: { width: 1440, height: 900 } })
for (const nom of demandes) {
  await page.context().clearCookies()
  if (role(nom)) await seConnecter(page, role(nom), BASE)
  else { await page.goto(BASE); await page.getByRole('button', { name: 'Se connecter' }).waitFor() }
  if (role(nom) && role(nom) !== 'administrateur') await page.getByText('Importer un contrat').first().waitFor()
  await page.waitForLoadState('networkidle')
  // Tableau de bord : fenêtre haute, pour montrer chaque section en entier.
  await page.setViewportSize({ width: 1440, height: nom.startsWith('admin_') ? 2000 : 900 })
  await ECRANS[nom](page)
  // Playwright fait défiler la page vers l'élément cliqué : on remet la zone principale en haut avant la capture.
  await page.evaluate(() => { document.querySelector('main')?.scrollTo(0, 0); document.querySelector('.overflow-y-auto')?.scrollTo(0, 0) })
  await page.waitForTimeout(600)
  // Pages longues du tableau de bord (D-037) : fenêtre agrandie à la hauteur réelle du contenu, pour tout montrer.
  if (nom.startsWith('admin_')) {
    const hauteur = await page.evaluate(() => {
      const zone = document.querySelector('.overflow-y-auto')
      return zone ? zone.scrollHeight + zone.getBoundingClientRect().top : document.body.scrollHeight
    })
    await page.setViewportSize({ width: 1440, height: Math.min(Math.max(900, Math.ceil(hauteur) + 24), 9000) })
    await page.waitForTimeout(800)
  }
  await page.screenshot({ path: `${SORTIE}${nom}.png` })
  console.log('capture', nom)
}
await navigateur.close()
