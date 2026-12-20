// Tests des sessions par rôle (D-036) : connexion, ce que chaque rôle voit, refus de l'API, déconnexion, expiration.
// Les comptes de démonstration sont créés par « creer_comptes demo » ; leurs mots de passe sont lus dans .env.
// Aucun statut de revue n'est modifié ici (la base de démonstration reste intacte) : les droits d'écriture sont
// testés côté API par tests/test_api_droits.py.
import { expect, test } from '@playwright/test'
import { seConnecter } from './comptes.mjs'

const V1 = /QT Imaging — NXC · Distribution \(V1\)/

test('connexion refusée : message identique, aucun détail', async ({ page }) => {
  await page.goto('/')
  await page.getByLabel('Nom d’utilisateur').fill('compte.inexistant')
  await page.getByLabel('Mot de passe').fill('un-mot-de-passe-quelconque')
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await expect(page.getByRole('alert')).toHaveText("Nom d'utilisateur ou mot de passe incorrect.")
})

test('analyste : ses contrats, « à vérifier » seulement, pas d’administration', async ({ page }) => {
  await seConnecter(page, 'analyste')
  await expect(page.getByLabel('Compte connecté')).toContainText('analyste')
  await expect(page.getByRole('radiogroup', { name: 'Contrats affichés' })).toHaveCount(0)
  await page.getByRole('button', { name: V1 }).first().click()
  await page.getByRole('tab', { name: 'Clauses' }).click()
  const revue = page.getByRole('group', { name: 'Statut de revue' }).first()
  await expect(revue.getByRole('button', { name: 'À vérifier' })).toBeEnabled()
  await expect(revue.getByRole('button', { name: 'Vérifié' })).toBeDisabled()
  await expect(revue.getByRole('button', { name: 'Rejeté' })).toBeDisabled()
  expect((await page.request.get('/api/admin/gel')).status()).toBe(403)
  expect((await page.request.get('/api/admin/utilisateurs')).status()).toBe(403)
})

test('relecteur : contrats de l’équipe, trois statuts, pas de gestion des comptes', async ({ page }) => {
  await seConnecter(page, 'relecteur')
  await expect(page.getByRole('radiogroup', { name: 'Contrats affichés' })).toBeVisible()
  await expect(page.getByText('importé par analyste').first()).toBeVisible()
  await page.getByRole('button', { name: V1 }).first().click()
  await page.getByRole('tab', { name: 'Clauses' }).click()
  const revue = page.getByRole('group', { name: 'Statut de revue' }).first()
  for (const statut of ['À vérifier', 'Vérifié', 'Rejeté']) await expect(revue.getByRole('button', { name: statut })).toBeEnabled()
  // « Mes contrats » : le relecteur n'a rien importé lui-même.
  await page.getByRole('radio', { name: 'Mes contrats' }).click()
  await expect(page.getByText('Aucun contrat. Importez un PDF pour commencer.')).toBeVisible()
  expect((await page.request.post('/api/admin/utilisateurs', { data: { nom: 'intrus', role: 'administrateur' }, headers: { Origin: 'http://localhost:5174' } })).status()).toBe(403)
})

test('administrateur : tableau de bord en 5 sections, aucun contenu de contrat', async ({ page }) => {
  await seConnecter(page, 'administrateur')
  await expect(page.getByRole('heading', { name: 'Tableau de bord' })).toBeVisible()
  await expect(page.getByText('Importer un contrat')).toHaveCount(0)
  await expect(page.getByText(/Jeu de test évalué une seule fois, le 2026-11-30/)).toBeVisible()
  await expect(page.getByText('Chaque fonctionnalité face au référentiel')).toBeVisible()
  await page.getByRole('tab', { name: 'Registre du gel' }).click()
  await expect(page.getByText(/Conforme au gel — D-031/)).toBeVisible()
  await page.getByRole('tab', { name: 'Utilisation' }).click()
  await expect(page.getByText('Indicateurs d’usage, non scientifiques.')).toBeVisible()
  await page.getByRole('tab', { name: 'Utilisateurs' }).click()
  await expect(page.getByRole('cell', { name: 'analyste', exact: true })).toBeVisible()
  await page.getByRole('tab', { name: 'Journal et santé' }).click()
  await expect(page.getByText('Dernières traces')).toBeVisible()
  expect((await page.request.get('/api/contrats')).status()).toBe(403)
  expect((await page.request.get('/api/contrats/514/clauses')).status()).toBe(403)
})

test('déconnexion puis session refusée', async ({ page }) => {
  await seConnecter(page, 'analyste')
  await page.getByRole('button', { name: 'Se déconnecter' }).click()
  await expect(page.getByText('Vous êtes déconnecté.')).toBeVisible()
  expect((await page.request.get('/api/auth/moi')).status()).toBe(401)
})

test('session perdue : retour à l’écran de connexion avec un message', async ({ page, context }) => {
  await seConnecter(page, 'analyste')
  await context.clearCookies()
  await page.getByRole('button', { name: V1 }).first().click()
  await expect(page.getByText('Votre session a expiré ou a été fermée : reconnectez-vous.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Se connecter' })).toBeVisible()
})
