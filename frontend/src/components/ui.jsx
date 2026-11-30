// Composants d'interface communs (esprit shadcn/ui, sans dépendance) : cartes, badges, états vides, squelettes, info-bulle.
import { useId, useState } from 'react'
import { Info } from 'lucide-react'
import { FAMILLE, libelleCertitude } from '../lib/familles'

export function Carte({ className = '', children, ...autres }) {
  return <div className={`carte ${className}`} {...autres}>{children}</div>
}

export function TitreSection({ icone: Icone, children, droite }) {
  return (
    <div className="mb-3 flex items-center gap-2">
      {Icone && <Icone size={16} className="text-or" aria-hidden />}
      <h3 className="text-[16px] font-semibold">{children}</h3>
      {droite && <div className="ml-auto">{droite}</div>}
    </div>
  )
}

export function Pastille({ famille, taille = 10 }) {
  return <span aria-hidden className="inline-block shrink-0 rounded-sm" style={{ width: taille, height: taille, background: FAMILLE[famille]?.couleur || '#999' }} />
}

export function BadgeFamille({ famille }) {
  const f = FAMILLE[famille]
  return (
    <span className="etiquette border" style={{ borderColor: `${f.couleur}55`, color: f.couleur, background: `${f.couleur}0F` }}>
      <Pastille famille={famille} taille={7} /> {f.nom}
    </span>
  )
}

const TONS = { fort: 'bg-nuit text-parchemin', moyen: 'bg-or-100 text-or-600 border border-or/40', faible: 'bg-parchemin-200 text-encre-doux', neutre: 'bg-parchemin-200 text-encre-doux' }

export function Certitude({ valeur, couleur }) {
  const l = libelleCertitude(valeur)
  return (
    <div className="flex items-center gap-2">
      <span className={`etiquette ${TONS[l.ton]}`}>{l.texte}</span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-parchemin-200" aria-hidden>
        <div className="h-full rounded-full" style={{ width: `${Math.round((valeur || 0) * 100)}%`, background: couleur }} />
      </div>
      <span className="w-9 text-right text-[11px] tabular-nums text-encre-pale">{valeur == null ? '—' : `${Math.round(valeur * 100)} %`}</span>
    </div>
  )
}

export function InfoBulle({ texte, libelle = 'Explication' }) {
  const [ouvert, setOuvert] = useState(false)
  const id = useId()
  return (
    <span className="relative inline-flex">
      <button type="button" aria-label={libelle} aria-describedby={ouvert ? id : undefined}
        onMouseEnter={() => setOuvert(true)} onMouseLeave={() => setOuvert(false)} onFocus={() => setOuvert(true)} onBlur={() => setOuvert(false)}
        className="text-encre-pale hover:text-or"><Info size={14} /></button>
      {ouvert && (
        <span role="tooltip" id={id} className="absolute left-1/2 top-6 z-30 w-72 -translate-x-1/2 rounded border border-trait bg-white p-3 text-[12px] font-normal leading-snug text-encre shadow-lg">
          {texte}
        </span>
      )}
    </span>
  )
}

export function EtatVide({ icone: Icone, titre, children, action }) {
  return (
    <div className="flex flex-col items-center justify-center rounded border border-dashed border-trait bg-white/60 px-6 py-12 text-center">
      {Icone && <Icone size={28} className="mb-3 text-or" aria-hidden />}
      <p className="font-titre text-[17px] font-semibold text-nuit">{titre}</p>
      {children && <p className="mt-1 max-w-md text-[13px] text-encre-doux">{children}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function Squelette({ lignes = 3, className = '' }) {
  return (
    <div className={`space-y-2 ${className}`} aria-busy="true" aria-label="Chargement">
      {Array.from({ length: lignes }, (_, i) => <div key={i} className="squelette h-4" style={{ width: `${90 - i * 12}%` }} />)}
    </div>
  )
}

export function Erreur({ children }) {
  return <div role="alert" className="rounded border border-resiliation/30 bg-resiliation/5 px-4 py-3 text-[13px] text-resiliation">{children}</div>
}

export function BadgeExperimental() {
  return <span className="etiquette border border-or/50 bg-or-100 text-or-600">expérimental</span>
}
