// Liste des clauses détectées (panneau de l'écran Document) : filtre par famille, tri, libellé de certitude, extrait.
import { useEffect, useRef } from 'react'
import { ArrowDownWideNarrow } from 'lucide-react'
import { FAMILLE, FAMILLES, AIDE_CERTITUDE } from '../lib/familles'
import { extrait } from '../lib/format'
import { defilerDans } from '../lib/defiler'
import { Certitude, InfoBulle, Pastille } from './ui'

export function FiltresFamilles({ clauses, actives, basculer }) {
  return (
    <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filtrer par famille">
      {FAMILLES.map((f) => {
        const n = clauses.filter((c) => c.famille === f.cle).length
        const on = actives.includes(f.cle)
        return (
          <button key={f.cle} type="button" aria-pressed={on} onClick={() => basculer(f.cle)}
            className={`etiquette border transition-colors ${on ? 'bg-white' : 'bg-transparent opacity-50'}`}
            style={{ borderColor: on ? f.couleur : '#DDD8CC', color: on ? f.couleur : '#5B6475' }}>
            <Pastille famille={f.cle} taille={7} /> {f.nom} <span className="tabular-nums">{n}</span>
          </button>
        )
      })}
    </div>
  )
}

export default function ListeClauses({ clauses, actives, basculer, tri, setTri, selection, onChoisir }) {
  const refs = useRef({})
  const liste = useRef(null)
  useEffect(() => { defilerDans(liste.current, refs.current[selection]) }, [selection])
  const visibles = clauses.filter((c) => actives.includes(c.famille))
    .sort((a, b) => (tri === 'page' ? a.page - b.page || a.debut - b.debut : (b.certitude ?? 0) - (a.certitude ?? 0)))
  return (
    <div className="carte flex max-h-[calc(100vh-230px)] flex-col">
      <div className="space-y-2.5 border-b border-trait p-3">
        <div className="flex items-center gap-2">
          <h3 className="whitespace-nowrap text-[15px] font-semibold">Clauses détectées</h3>
          <span className="text-[12px] text-encre-pale tabular-nums">{visibles.length}/{clauses.length}</span>
          <InfoBulle texte={AIDE_CERTITUDE} libelle="Pourquoi des clauses peu certaines ?" />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-[12px] text-encre-doux">Familles et tri</span>
          <label className="ml-auto flex items-center gap-1 text-[12px] text-encre-doux">
            <ArrowDownWideNarrow size={13} aria-hidden /><span className="sr-only">Trier par</span>
            <select value={tri} onChange={(e) => setTri(e.target.value)} className="rounded border border-trait bg-white px-1.5 py-0.5 text-[12px]">
              <option value="page">par page</option><option value="certitude">par certitude</option>
            </select>
          </label>
        </div>
        <FiltresFamilles clauses={clauses} actives={actives} basculer={basculer} />
      </div>
      <ul ref={liste} aria-label="Liste des clauses" className="relative flex-1 space-y-1 overflow-y-auto p-2">
        {visibles.length === 0 && <li className="p-4 text-center text-[12px] text-encre-doux">Aucune clause pour ces familles.</li>}
        {visibles.map((c) => {
          const f = FAMILLE[c.famille]
          const actif = selection === c.resultat_id
          return (
            <li key={c.resultat_id} ref={(el) => { refs.current[c.resultat_id] = el }}>
              <button type="button" onClick={() => onChoisir(c)} aria-current={actif ? 'true' : undefined}
                className={`w-full rounded border-2 p-2.5 text-left transition-colors ${actif ? 'border-or bg-or-100/40' : 'border-transparent hover:bg-parchemin'}`}>
                <div className="flex items-center gap-2 text-[13px]">
                  <Pastille famille={c.famille} /><span className="font-semibold" style={{ color: f.couleur }}>{f.nom}</span>
                  <span className="ml-auto text-[11px] text-encre-pale">p. {c.page}</span>
                </div>
                {c.section && <p className="mt-0.5 truncate text-[11px] font-medium uppercase tracking-wide text-encre-doux">{c.section}</p>}
                <p className="mt-1 text-[12px] leading-snug text-encre">{extrait(c.citation, 120)}</p>
                <div className="mt-2"><Certitude valeur={c.certitude} couleur={f.couleur} /></div>
              </button>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
