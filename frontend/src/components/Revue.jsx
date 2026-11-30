// Revue humaine (F6) : « à vérifier » / « vérifié » / « rejeté », statut enregistré en base et conservé.
import { useState } from 'react'
import { CircleCheck, CircleHelp, CircleX } from 'lucide-react'
import { envoyerJson } from '../lib/api'

const STATUTS = [
  { cle: 'a_verifier', nom: 'À vérifier', icone: CircleHelp, actif: 'bg-or text-white border-or' },
  { cle: 'verifie', nom: 'Vérifié', icone: CircleCheck, actif: 'bg-confidentialite text-white border-confidentialite' },
  { cle: 'rejete', nom: 'Rejeté', icone: CircleX, actif: 'bg-encre-doux text-white border-encre-doux' },
]


export default function Revue({ contratId, cible, cle, revues, onChange, compact = false }) {
  const actuel = revues?.[`${cible}:${cle}`]?.statut
  const [envoi, setEnvoi] = useState(false)
  async function choisir(statut) {
    setEnvoi(true)
    try { await envoyerJson(`/contrats/${contratId}/revues`, { cible, cle: String(cle), statut }); await onChange() } finally { setEnvoi(false) }
  }
  return (
    <span className="inline-flex gap-1" role="group" aria-label="Statut de revue">
      {STATUTS.map(({ cle: s, nom, icone: Icone, actif }) => (
        <button key={s} type="button" disabled={envoi} aria-pressed={actuel === s} onClick={() => choisir(s)} title={nom}
          className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium transition-colors ${actuel === s ? actif : 'border-trait bg-white text-encre-doux hover:border-or/60'}`}>
          <Icone size={12} aria-hidden />{!compact && nom}
        </button>
      ))}
    </span>
  )
}
