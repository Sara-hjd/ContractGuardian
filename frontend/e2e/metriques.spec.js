// Tests de la section « Fonctionnalités et métriques » (D-037) : vue d'ensemble, une page par fonctionnalité F1 à F7,
// graphiques de l'ancienne section « Qualité » présents dans F2, F4 et F5, mentions obligatoires (essais jamais sur
// le test, calculs après coup, F3 sans qualité mesurée). Lecture seule : rien n'est modifié.
import { expect, test } from '@playwright/test'
import { seConnecter } from './comptes.mjs'

async function ouvrir(page, cle) {
  await page.getByRole('tablist', { name: 'Fonctionnalités' }).getByRole('tab', { name: new RegExp(`^${cle} · `) }).click()
  await expect(page.getByRole('heading', { name: new RegExp(`^${cle} · `) })).toBeVisible()
}

test.beforeEach(async ({ page }) => {
  await seConnecter(page, 'administrateur')
  await expect(page.getByRole('tab', { name: 'Fonctionnalités et métriques', selected: true })).toBeVisible()
})

test('vue d’ensemble : correspondance avec le référentiel et règle D-037', async ({ page }) => {
  await expect(page.getByText('Chaque fonctionnalité face au référentiel')).toBeVisible()
  await expect(page.getByText(/Tout calcul fait après le test sur des résultats enregistrés est descriptif/)).toBeVisible()
  await expect(page.getByRole('tab', { name: 'Qualité des modèles' })).toHaveCount(0)
  for (const cle of ['F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7']) {
    await ouvrir(page, cle)
    await expect(page.getByText('Pourquoi cette ligne (l’analogie) :')).toBeVisible()
    await expect(page.getByText(/jamais sur le test : c'est sur eux que les modèles/)).toBeVisible()
    await expect(page.getByText('5. Éléments d’analyse attendus par le référentiel')).toBeVisible()
  }
})

test('F2, F4, F5 : les graphiques de l’ancienne section « Qualité » sont là', async ({ page }) => {
  await ouvrir(page, 'F2')
  await expect(page.getByText('Validation et test, côte à côte')).toBeVisible()
  await expect(page.getByText(/Comparaison des méthodes : baselines face au modèle retenu/)).toBeVisible()
  await expect(page.getByText('Calibration de la certitude affichée (ECE)')).toBeVisible()
  await expect(page.getByText('Courbes d’entraînement (MLflow, validation)')).toBeVisible()
  await expect(page.getByText('Non disponibles : les scores et prédictions du test n’ont pas été sauvegardés.')).toBeVisible()
  await ouvrir(page, 'F4')
  await expect(page.getByText('Validation et test, côte à côte')).toBeVisible()
  await expect(page.getByText('Calibration de la certitude affichée (ECE)')).toBeVisible()
  await expect(page.getByText('Courbes d’entraînement (MLflow, validation)')).toBeVisible()
  await ouvrir(page, 'F5')
  await expect(page.getByText('Validation et test, côte à côte')).toBeVisible()
  await expect(page.getByText(/Calculé après coup le 2026-12-20/).first()).toBeVisible()
  await expect(page.getByText('p50 (médiane)')).toBeVisible()
})

test('F3 : référence « toujours alerter » et aucune qualité mesurée sans annotations', async ({ page }) => {
  await ouvrir(page, 'F3')
  await expect(page.getByRole('note').filter({ hasText: /Aucune qualité n'est mesurée tant que les annotations de Sara et d'Ilyas/ })).toBeVisible()
  await expect(page.getByText('Référence « toujours alerter »', { exact: true })).toBeVisible()
  await expect(page.getByText('41 / 47 (87 %)')).toBeVisible()
  await expect(page.getByText('47 / 47 (100 %)')).toBeVisible()
})
