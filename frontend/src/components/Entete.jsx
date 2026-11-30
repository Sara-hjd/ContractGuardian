// En-tête permanent : logo, nom, bandeau « aide à la lecture » (toujours visible), accès aux limites de l'outil.
import { useState } from 'react'
import { Scale, ShieldCheck, X } from 'lucide-react'

export default function Entete({ sante }) {
  const [limites, setLimites] = useState(false)
  return (
    <header className="sticky top-0 z-40 bg-nuit text-parchemin shadow-sm">
      <div className="flex items-center gap-3 px-6 py-3">
        <div className="grid h-8 w-8 place-items-center rounded bg-or text-white" aria-hidden><Scale size={18} /></div>
        <div className="leading-tight">
          <p className="font-titre text-[19px] font-semibold text-parchemin">ContractGuardian</p>
          <p className="text-[11px] text-parchemin/60">Lecture assistée de contrats commerciaux en anglais</p>
        </div>
        <button type="button" onClick={() => setLimites(true)} className="ml-6 text-[12px] text-parchemin/80 underline underline-offset-2 hover:text-white">
          Périmètre et limites de l’outil
        </button>
        <span className="ml-auto inline-flex items-center gap-1.5 rounded-full border border-or px-3 py-1 text-[12px] font-medium text-parchemin">
          <ShieldCheck size={14} className="text-or" aria-hidden /> Aide à la lecture — pas un avis juridique
        </span>
      </div>
      {limites && (
        <div role="dialog" aria-modal="true" aria-label="Périmètre et limites" className="fixed inset-0 z-50 grid place-items-center bg-nuit/40 p-4" onClick={() => setLimites(false)}>
          <div className="w-full max-w-xl rounded bg-white p-6 text-encre shadow-xl" onClick={(e) => e.stopPropagation()}>
            <div className="mb-3 flex items-center">
              <h2 className="text-[20px] font-semibold">Périmètre et limites de l’outil</h2>
              <button type="button" aria-label="Fermer" className="ml-auto text-encre-doux hover:text-encre" onClick={() => setLimites(false)}><X size={18} /></button>
            </div>
            <ul className="list-disc space-y-2 pl-5 text-[13px]">
              {(sante?.limites || []).map((l) => <li key={l}>{l}</li>)}
            </ul>
            <p className="mt-4 text-[12px] text-encre-pale">Modèles figés : {sante?.gel || '—'}</p>
          </div>
        </div>
      )}
    </header>
  )
}
