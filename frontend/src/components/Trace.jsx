// Trace d'une réponse (F7) : versions des modèles figés, passages récupérés, durée.
import { useState } from 'react'
import { ChevronDown, Fingerprint } from 'lucide-react'
import { appeler } from '../lib/api'

export default function Trace({ id }) {
  const [trace, setTrace] = useState(null)
  const [ouvert, setOuvert] = useState(false)
  if (!id) return null
  async function basculer() {
    if (!trace) setTrace(await appeler(`/executions/${id}`).catch(() => ({ erreur: true })))
    setOuvert((o) => !o)
  }
  return (
    <div className="mt-2">
      <button type="button" onClick={basculer} aria-expanded={ouvert} className="inline-flex items-center gap-1 text-[11px] text-encre-doux hover:text-or-600">
        <Fingerprint size={12} aria-hidden /> trace n° {id} <ChevronDown size={12} className={`transition-transform ${ouvert ? 'rotate-180' : ''}`} aria-hidden />
      </button>
      {ouvert && trace && !trace.erreur && (
        <div className="mt-2 rounded border border-trait bg-parchemin/50 p-3 text-[11.5px]">
          <p className="text-encre-doux">{trace.type} · {trace.cree_le.slice(0, 19).replace('T', ' ')} · {trace.duree_s} s · modèles {trace.versions.gel}</p>
          <p className="mt-1 text-encre-doux">LLM : {trace.versions.rag.llm_configure} (température {trace.versions.rag.temperature}, graine {trace.versions.rag.graine}) · recherche : {trace.versions.rag.recherche}</p>
          {trace.passages.length > 0 && (
            <table className="mt-2 w-full text-left tabular-nums">
              <thead className="text-encre-pale"><tr><th className="font-medium">Passage lu</th><th className="font-medium">Page</th><th className="font-medium">Rang mots / sens</th><th className="font-medium">Similarité</th></tr></thead>
              <tbody>{trace.passages.map((p, i) => (
                <tr key={i} className="border-t border-trait"><td>{p.segment_id ?? p.segment_explicatif ?? '—'}</td><td>{p.page ?? '—'}</td>
                  <td>{p.rang_mots ?? '—'} / {p.rang_sens ?? '—'}</td><td>{p.similarite ?? p.score_rrf ?? '—'}</td></tr>))}</tbody>
            </table>
          )}
        </div>
      )}
    </div>
  )
}
