// Revue humaine (F6) : « à vérifier » / « vérifié » / « rejeté », statut enregistré en base et conservé.
// D-036 : l'analyste marque « à vérifier » ; seul le relecteur tranche (vérifié / rejeté). Chaque changement est
// tracé côté API (qui, quand, ancien et nouveau statut) ; ici, les boutons non permis sont désactivés.
import { useState } from 'react'
import { CircleCheck, CircleHelp, CircleX } from 'lucide-react'
import { envoyerJson } from '../lib/api'
import { peutDonner, useSession } from '../lib/session'

const STATUTS = [
  { cle: 'a_verifier', nom: 'À vérifier', icone: CircleHelp, actif: 'bg-or text-white border-or' },
  { cle: 'verifie', nom: 'Vérifié', icone: CircleCheck, actif: 'bg-confidentialite text-white border-confidentialite' },
  { cle: 'rejete', nom: 'Rejeté', icone: CircleX, actif: 'bg-encre-doux text-white border-encre-doux' },
]


export default function Revue({ contratId, cible, cle, revues, onChange, compact = false }) {
  const { compte } = useSession()
  const revue = revues?.[`${cible}:${cle}`]
  const actuel = revue?.statut
  const [envoi, setEnvoi] = useState(false)
  const [erreur, setErreur] = useState('')
  async function choisir(statut) {
    setEnvoi(true); setErreur('')
    try { await envoyerJson(`/contrats/${contratId}/revues`, { cible, cle: String(cle), statut }); await onChange() }
    catch (e) { setErreur(e.message) } finally { setEnvoi(false) }
  }
  const auteur = revue?.par ? `${revue.par}, le ${revue.maj_le.slice(0, 16).replace('T', ' ')}` : ''
  return (
    <span className="inline-flex gap-1" role="group" aria-label="Statut de revue" title={auteur ? `Dernier changement : ${auteur}` : undefined}>
      {STATUTS.map(({ cle: s, nom, icone: Icone, actif }) => {
        const permis = peutDonner(compte?.role, s)
        return (
        <button key={s} type="button" disabled={envoi || !permis} aria-pressed={actuel === s} onClick={() => choisir(s)}
          title={permis ? nom : `${nom} : réservé au relecteur`}
          className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium transition-colors disabled:cursor-not-allowed ${actuel === s ? actif : `border-trait bg-white text-encre-doux ${permis ? 'hover:border-or/60' : 'opacity-45'}`}`}>
          <Icone size={12} aria-hidden />{!compact && nom}
        </button>
        )
      })}
      {erreur && <span className="text-[11px] text-resiliation" role="alert">{erreur}</span>}
    </span>
  )
}
