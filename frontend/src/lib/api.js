// Appels à l'API FastAPI (relayée par Vite sous /api, sans problème de CORS).
export const API = '/api'

export async function appeler(chemin, options = {}) {
  const reponse = await fetch(API + chemin, options)
  const donnees = await reponse.json().catch(() => ({}))
  if (!reponse.ok) throw new Error(donnees.detail || `Erreur ${reponse.status}`)
  return donnees
}

export const envoyerJson = (chemin, corps) =>
  appeler(chemin, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) })
