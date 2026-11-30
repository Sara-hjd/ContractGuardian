// Écran Comparer (V1/V2, D-032) : résumé par famille, vue côte à côte, mots retirés et ajoutés surlignés.
import { useMemo, useState } from 'react'
import { GitCompareArrows, Loader2 } from 'lucide-react'
import { appeler } from '../lib/api'
import { FAMILLES } from '../lib/familles'
import { diffMots } from '../lib/diff'
import { nomLisible } from '../lib/format'
import { BadgeFamille, Carte, EtatVide, Erreur, InfoBulle } from '../components/ui'
import Trace from '../components/Trace'

const TYPES = { modifié: 'bg-or-100 text-or-600 border-or/40', ajouté: 'bg-confidentialite/10 text-confidentialite border-confidentialite/30', supprimé: 'bg-parchemin-200 text-encre-doux border-trait' }

function Texte({ morceaux, cote }) {
  return (
    <p className="text-[12.5px] leading-relaxed">
      {morceaux.map((m, i) => (/^\s+$/.test(m.t) ? ' ' : m.op === 'egal' ? <span key={i}>{m.t}</span>
        : cote === 'gauche' ? <del key={i} className="rounded-sm bg-[#F9E0DE] text-[#7A1F1F]">{m.t}</del>
          : <ins key={i} className="rounded-sm bg-[#DDF0E3] text-[#14532D] no-underline">{m.t}</ins>))}
    </p>
  )
}

function Colonne({ titre, segment, morceaux, cote, voir }) {
  return (
    <div className="min-w-0 flex-1 rounded border border-trait bg-white p-3">
      <div className="mb-1.5 flex items-center gap-2 text-[11px] text-encre-doux"><span className="font-semibold uppercase tracking-wide">{titre}</span>
        {segment && <button type="button" onClick={() => voir?.(segment.page, segment.segment_id)} disabled={!voir} className="ml-auto rounded border border-trait px-2 py-0.5 tabular-nums enabled:hover:border-or">p. {segment.page}</button>}</div>
      {segment ? (morceaux ? <Texte morceaux={morceaux} cote={cote} /> : <p className="text-[12.5px] leading-relaxed">{segment.citation}</p>)
        : <p className="text-[12px] italic text-encre-pale">{cote === 'gauche' ? 'Absent de la version 1' : 'Absent de la version 2'}</p>}
    </div>
  )
}

export default function Comparer({ contrat, contrats, voir }) {
  const autres = contrats.filter((c) => c.id !== contrat.id)
  const [v1, setV1] = useState(autres.find((c) => c.titre.includes('v1'))?.id || autres[0]?.id || '')
  const [resultat, setResultat] = useState(null)
  const [attente, setAttente] = useState(false)
  const [famille, setFamille] = useState('')
  const [horsFamilles, setHorsFamilles] = useState(false)
  async function lancer() {
    setAttente(true); setResultat(null)
    try { setResultat(await appeler(`/comparaisons?v1=${v1}&v2=${contrat.id}`)) } catch (e) { setResultat({ erreur: e.message }) }
    setAttente(false)
  }
  const liste = useMemo(() => (resultat?.changements || [])
    .filter((c) => (horsFamilles ? true : c.familles.length > 0))
    .filter((c) => !famille || c.familles.includes(famille)), [resultat, horsFamilles, famille])
  if (autres.length === 0) return <EtatVide icone={GitCompareArrows} titre="Une seule version disponible">Importez une autre version de ce contrat pour la comparer.</EtatVide>
  const nbHors = (resultat?.changements || []).filter((c) => c.familles.length === 0).length

  return (
    <div className="space-y-4">
      <Carte className="flex flex-wrap items-center gap-3 p-4 text-[13px]">
        <GitCompareArrows size={17} className="text-or" aria-hidden />
        <label>Version 1{' '}
          <select value={v1} onChange={(e) => setV1(e.target.value)} className="ml-1 rounded border border-trait bg-white px-2 py-1">{autres.map((c) => <option key={c.id} value={c.id}>{nomLisible(c.titre)}</option>)}</select>
        </label>
        <span className="text-encre-pale">→</span>
        <span>Version 2 : <strong className="text-nuit">{nomLisible(contrat.titre)}</strong></span>
        <button type="button" className="bouton-principal ml-auto" onClick={lancer} disabled={attente || !v1}>{attente ? <Loader2 size={14} className="animate-spin" /> : <GitCompareArrows size={14} />} Comparer</button>
      </Carte>
      {resultat?.erreur && <Erreur>Comparaison impossible : {resultat.erreur}</Erreur>}
      {!resultat && !attente && <EtatVide icone={GitCompareArrows} titre="Comparer deux versions d’un contrat">Choisissez la version 1 puis lancez la comparaison : passages ajoutés, supprimés ou modifiés, avec les familles de clauses touchées.</EtatVide>}
      {resultat?.changements && (
        <>
          <div className="grid gap-4 lg:grid-cols-[1fr_1.4fr]">
            <Carte className="p-4">
              <p className="mb-2 flex items-center gap-2 text-[13px] font-semibold text-nuit">Résumé par famille <InfoBulle texte="Cliquer sur une famille filtre les changements. Le seuil de 0,6 qui sépare « modifié » de « supprimé + ajouté » est fixé à la main et n’a pas été évalué (D-032) : partez de ce résumé." /></p>
              <table className="w-full text-[12.5px] tabular-nums">
                <thead className="text-[11px] text-encre-doux"><tr><th className="text-left font-medium">Famille</th><th className="font-medium">Modifiés</th><th className="font-medium">Ajoutés</th><th className="font-medium">Supprimés</th></tr></thead>
                <tbody>{FAMILLES.map((f) => {
                  const n = resultat.resume[f.cle] || { modifié: 0, ajouté: 0, supprimé: 0 }
                  return (
                    <tr key={f.cle} className={`cursor-pointer border-t border-trait ${famille === f.cle ? 'bg-or-100/60' : 'hover:bg-parchemin'}`} onClick={() => setFamille(famille === f.cle ? '' : f.cle)}>
                      <td className="py-1.5"><BadgeFamille famille={f.cle} /></td><td className="text-center">{n['modifié']}</td><td className="text-center">{n['ajouté']}</td><td className="text-center">{n['supprimé']}</td>
                    </tr>)
                })}</tbody>
              </table>
            </Carte>
            <Carte className="p-4 text-[12.5px] text-encre-doux">
              <p className="font-semibold text-nuit">Lecture</p>
              <p className="mt-1">{resultat.changements.length} changement(s) détecté(s), dont {resultat.changements.length - nbHors} dans les quatre familles. {resultat.note}</p>
              <label className="mt-3 flex items-center gap-2"><input type="checkbox" checked={horsFamilles} onChange={(e) => setHorsFamilles(e.target.checked)} />Afficher aussi les {nbHors} changements hors des quatre familles</label>
              <p className="mt-3 flex flex-wrap gap-3 text-[11.5px]"><span><del className="rounded-sm bg-[#F9E0DE] px-1 text-[#7A1F1F]">retiré</del> en version 1</span><span><ins className="rounded-sm bg-[#DDF0E3] px-1 text-[#14532D] no-underline">ajouté</ins> en version 2</span></p>
              <Trace id={resultat.trace_id} />
            </Carte>
          </div>
          <p className="text-[12px] text-encre-pale">{liste.length} changement(s) affiché(s){famille && ` · famille : ${famille}`}</p>
          {liste.map((c, i) => {
            const d = c.type === 'modifié' ? diffMots(c.v1.citation, c.v2.citation) : null
            return (
              <article key={i} className="carte p-4">
                <header className="mb-2 flex flex-wrap items-center gap-2">
                  <span className={`etiquette border ${TYPES[c.type]}`}>{c.type}</span>
                  {c.familles.map((f) => <BadgeFamille key={f} famille={f} />)}
                  {c.similarite != null && <span className="text-[11px] text-encre-pale">similarité {c.similarite}</span>}
                </header>
                <div className="flex flex-col gap-3 lg:flex-row">
                  <Colonne titre="Version 1" segment={c.v1} morceaux={d?.gauche} cote="gauche" />
                  <Colonne titre="Version 2" segment={c.v2} morceaux={d?.droite} cote="droite" voir={voir} />
                </div>
              </article>
            )
          })}
        </>
      )}
    </div>
  )
}
