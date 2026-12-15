// Comptes de démonstration pour les tests et les captures (D-036) : les mots de passe sont lus dans le .env
// de la racine (jamais commité), jamais écrits dans le dépôt ni affichés.
import { existsSync, readFileSync } from 'fs'

const ENV = new URL('../../.env', import.meta.url).pathname

function lireEnv() {
  if (!existsSync(ENV)) return {}
  return Object.fromEntries(readFileSync(ENV, 'utf-8').split('\n').filter((l) => l.includes('=') && !l.trim().startsWith('#'))
    .map((l) => [l.slice(0, l.indexOf('=')).trim(), l.slice(l.indexOf('=') + 1).trim()]))
}

const env = { ...lireEnv(), ...process.env }
export const COMPTES = {
  analyste: { nom: 'analyste.demo', motDePasse: env.CG_DEMO_ANALYSTE_MOT_DE_PASSE },
  relecteur: { nom: 'relecteur.demo', motDePasse: env.CG_DEMO_RELECTEUR_MOT_DE_PASSE },
  administrateur: { nom: 'admin.demo', motDePasse: env.CG_DEMO_ADMIN_MOT_DE_PASSE },
}

// Connexion par l'écran de connexion (comme un utilisateur), puis attente de l'espace du rôle.
export async function seConnecter(page, role, base = '') {
  const compte = COMPTES[role]
  if (!compte.motDePasse) throw new Error(`Mot de passe de ${compte.nom} absent du .env : lancer « creer_comptes secrets » puis « demo ».`)
  await page.goto(`${base}/`)
  await page.getByLabel('Nom d’utilisateur').fill(compte.nom)
  await page.getByLabel('Mot de passe').fill(compte.motDePasse)
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await page.getByRole('button', { name: 'Se déconnecter' }).waitFor()
}
