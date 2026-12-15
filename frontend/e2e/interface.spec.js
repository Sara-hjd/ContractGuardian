// Tests de l'interface sur le contrat QT Imaging (V1) : affichage des clauses, clic vers la page, abstention.
// D-036 : connexion avec le compte de démonstration « analyste » (mot de passe lu dans .env).
import { expect, test } from '@playwright/test'
import { seConnecter } from './comptes.mjs'

async function ouvrirContrat(page) {
  await seConnecter(page, 'analyste')
  await page.getByRole('button', { name: /QT Imaging — NXC · Distribution \(V1\)/ }).first().click()
  await expect(page.getByRole('tab', { name: 'Synthèse' })).toHaveAttribute('aria-selected', 'true')
}

test('les clauses s’affichent avec famille, page et libellé de certitude', async ({ page }) => {
  await ouvrirContrat(page)
  await page.getByRole('tab', { name: 'Clauses' }).click()
  const lignes = page.locator('tbody tr')
  await expect(lignes.first()).toBeVisible()
  expect(await lignes.count()).toBeGreaterThan(5)
  await expect(page.getByText(/^(probable|possible|à confirmer)$/).first()).toBeVisible()
  // Filtre par famille : en ne gardant que la responsabilité, toutes les lignes sont de cette famille.
  for (const nom of ['Durée', 'Résiliation', 'Confidentialité']) await page.getByRole('button', { name: new RegExp(`^${nom} \\d+`) }).click()
  const familles = await page.locator('tbody tr td:first-child').allInnerTexts()
  expect(familles.every((f) => f.includes('Responsabilité'))).toBe(true)
})

test('un clic sur la page d’une clause ouvre le document à la bonne page, clause sélectionnée', async ({ page }) => {
  await ouvrirContrat(page)
  await page.getByRole('tab', { name: 'Clauses' }).click()
  await page.getByRole('button', { name: 'p. 8' }).first().click()
  await expect(page.getByRole('tab', { name: 'Document' })).toHaveAttribute('aria-selected', 'true')
  await expect(page.getByText('Page 8 / 10')).toBeVisible()
  await expect(page.getByRole('list', { name: 'Liste des clauses' }).locator('button[aria-current="true"]')).toBeVisible()
})

test('l’abstention est affichée clairement avec sa raison', async ({ page }) => {
  // Réponse simulée de l'API : on teste l'affichage, pas le modèle.
  await page.route('**/api/contrats/*/questions', (route) => route.fulfill({ json: {
    abstention: true, raison: 'aucun passage assez proche de la question', citations: [], trace_id: null, avertissement: '' } }))
  await ouvrirContrat(page)
  await page.getByRole('tab', { name: 'Questions' }).click()
  await page.getByLabel('Votre question').fill('Is there an arbitration clause?')
  await page.getByRole('button', { name: 'Demander' }).click()
  await expect(page.getByText('Pas de réponse fiable dans ce contrat')).toBeVisible()
  await expect(page.getByText(/aucun passage assez proche de la question/)).toBeVisible()
})
