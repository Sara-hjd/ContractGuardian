// Changer son propre mot de passe (D-036) : 12 caractères minimum ; toutes les sessions sont ensuite fermées.
import { useState } from 'react'
import { X } from 'lucide-react'
import { envoyerJson } from '../lib/api'

export default function MotDePasse({ onFermer, onChange }) {
  const [actuel, setActuel] = useState('')
  const [nouveau, setNouveau] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [erreur, setErreur] = useState('')
  const trop_court = nouveau.length > 0 && nouveau.length < 12
  const differents = confirmation.length > 0 && confirmation !== nouveau

  async function valider(e) {
    e.preventDefault()
    try { await envoyerJson('/auth/mot-de-passe', { actuel, nouveau }); onChange() } catch (err) { setErreur(err.message) }
  }
  return (
    <div role="dialog" aria-modal="true" aria-label="Changer mon mot de passe" className="fixed inset-0 z-50 grid place-items-center bg-nuit/40 p-4" onClick={onFermer}>
      <form onSubmit={valider} className="w-full max-w-sm rounded bg-white p-6 text-encre shadow-xl" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center">
          <h2 className="text-[20px] font-semibold">Changer mon mot de passe</h2>
          <button type="button" aria-label="Fermer" className="ml-auto text-encre-doux hover:text-encre" onClick={onFermer}><X size={18} /></button>
        </div>
        {[['Mot de passe actuel', actuel, setActuel, 'current-password'], ['Nouveau mot de passe (12 caractères minimum)', nouveau, setNouveau, 'new-password'],
          ['Confirmer le nouveau mot de passe', confirmation, setConfirmation, 'new-password']].map(([libelle, valeur, changer, auto]) => (
          <label key={libelle} className="mt-3 block text-[12px] font-semibold text-encre-doux">{libelle}
            <input type="password" className="champ mt-1" autoComplete={auto} required value={valeur} onChange={(e) => changer(e.target.value)} />
          </label>
        ))}
        {(trop_court || differents || erreur) && (
          <p className="mt-3 text-[12px] text-resiliation" role="alert">{trop_court ? 'Au moins 12 caractères.' : differents ? 'Les deux saisies diffèrent.' : erreur}</p>
        )}
        <p className="mt-3 text-[11.5px] text-encre-pale">Toutes vos sessions seront fermées : vous vous reconnecterez avec le nouveau mot de passe.</p>
        <div className="mt-5 flex justify-end gap-2">
          <button type="button" className="bouton" onClick={onFermer}>Annuler</button>
          <button type="submit" className="bouton-principal" disabled={!actuel || nouveau.length < 12 || nouveau !== confirmation}>Enregistrer</button>
        </div>
      </form>
    </div>
  )
}
