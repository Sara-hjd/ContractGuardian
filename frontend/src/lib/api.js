// Appels à l'API FastAPI (relayée par Vite sous /api, sans problème de CORS).
// La session est un cookie HttpOnly (D-036) : le navigateur l'envoie seul, le JavaScript ne peut pas le lire.
export const API = '/api'
export const SESSION_EXPIREE = 'cg:session-expiree'

export async function appeler(chemin, options = {}) {
  const reponse = await fetch(API + chemin, { credentials: 'same-origin', ...options })
  const donnees = await reponse.json().catch(() => ({}))
  // 401 = pas de session ou session expirée : l'application revient à l'écran de connexion
  // (sauf pour les routes /auth, qui gèrent elles-mêmes leur réponse).
  if (reponse.status === 401 && !chemin.startsWith('/auth/')) window.dispatchEvent(new Event(SESSION_EXPIREE))
  if (!reponse.ok) {
    const erreur = new Error(typeof donnees.detail === 'string' ? donnees.detail : `Erreur ${reponse.status}`)
    erreur.statut = reponse.status
    throw erreur
  }
  return donnees
}

const envoyer = (methode) => (chemin, corps) =>
  appeler(chemin, { method: methode, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps ?? {}) })
export const envoyerJson = envoyer('POST')
export const modifierJson = envoyer('PATCH')
