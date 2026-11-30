// Écran Clauses : tableau filtrable et triable, certitude (libellé + barre), page cliquable, statut de revue.
import { useEffect, useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, ListChecks, Search } from 'lucide-react'
import { appeler } from '../lib/api'
import { AIDE_CERTITUDE, FAMILLE, FAMILLES, SEUILS_LIBELLE } from '../lib/familles'
import { extrait } from '../lib/format'
import { Certitude, EtatVide, Erreur, InfoBulle, Pastille, Squelette } from '../components/ui'
import { FiltresFamilles } from '../components/ListeClauses'
import Revue from '../components/Revue'
import { useRevues } from '../lib/useRevues'

const COLONNES = [
  { cle: 'famille', nom: 'Famille' }, { cle: 'page', nom: 'Page' }, { cle: 'section', nom: 'Section et extrait' },
  { cle: 'certitude', nom: 'Certitude' }, { cle: 'revue', nom: 'Revue' },
]

export default function Clauses({ contrat, voir, filtre }) {
  const [clauses, setClauses] = useState(null)
  const [erreur, setErreur] = useState('')
  const [actives, setActives] = useState(filtre?.famille ? [filtre.famille] : FAMILLES.map((f) => f.cle))
  const [tri, setTri] = useState({ cle: 'page', sens: 1 })
  const [texte, setTexte] = useState('')
  const [statut, setStatut] = useState('tous')
  const [revues, rechargerRevues] = useRevues(contrat.id)
  useEffect(() => { appeler(`/contrats/${contrat.id}/clauses`).then((d) => setClauses(d.clauses)).catch((e) => setErreur(e.message)) }, [contrat.id])

  const lignes = useMemo(() => {
    if (!clauses) return []
    const statutDe = (c) => revues[`clause:${c.resultat_id}`]?.statut || 'non_revu'
    return clauses
      .filter((c) => actives.includes(c.famille))
      .filter((c) => statut === 'tous' || statutDe(c) === statut)
      .filter((c) => !texte || `${c.section || ''} ${c.citation}`.toLowerCase().includes(texte.toLowerCase()))
      .sort((a, b) => {
        const v = { famille: (x) => FAMILLES.findIndex((f) => f.cle === x.famille), page: (x) => x.page * 1e6 + x.debut,
          section: (x) => x.section || '', certitude: (x) => x.certitude ?? 0, revue: statutDe }[tri.cle]
        return (v(a) > v(b) ? 1 : v(a) < v(b) ? -1 : 0) * tri.sens
      })
  }, [clauses, actives, statut, texte, tri, revues])

  if (erreur) return <Erreur>Impossible de charger les clauses : {erreur}</Erreur>
  if (!clauses) return <Squelette lignes={8} />
  if (clauses.length === 0) return <EtatVide icone={ListChecks} titre="Aucune clause détectée">Aucun passage de ce contrat ne dépasse les seuils des quatre familles.</EtatVide>
  const basculer = (f) => setActives((a) => (a.includes(f) ? a.filter((x) => x !== f) : [...a, f]))

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <FiltresFamilles clauses={clauses} actives={actives} basculer={basculer} />
        <label className="relative ml-auto">
          <span className="sr-only">Rechercher dans les clauses</span>
          <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-encre-pale" aria-hidden />
          <input className="champ w-64 py-1.5 pl-8" placeholder="Rechercher un mot…" value={texte} onChange={(e) => setTexte(e.target.value)} />
        </label>
        <label className="text-[12px] text-encre-doux">Revue{' '}
          <select value={statut} onChange={(e) => setStatut(e.target.value)} className="rounded border border-trait bg-white px-1.5 py-1 text-[12px]">
            <option value="tous">toutes</option><option value="non_revu">non revues</option><option value="a_verifier">à vérifier</option>
            <option value="verifie">vérifiées</option><option value="rejete">rejetées</option>
          </select>
        </label>
      </div>
      <div className="carte overflow-hidden">
        <table className="w-full border-collapse text-left text-[13px]">
          <thead className="bg-parchemin text-[11px] uppercase tracking-wider text-encre-doux">
            <tr>
              {COLONNES.map((col) => (
                <th key={col.cle} scope="col" className="px-3 py-2 font-semibold" aria-sort={tri.cle === col.cle ? (tri.sens === 1 ? 'ascending' : 'descending') : 'none'}>
                  <button type="button" className="inline-flex items-center gap-1 hover:text-nuit" onClick={() => setTri((t) => ({ cle: col.cle, sens: t.cle === col.cle ? -t.sens : 1 }))}>
                    {col.nom}{tri.cle === col.cle && (tri.sens === 1 ? <ArrowUp size={11} /> : <ArrowDown size={11} />)}
                  </button>
                  {col.cle === 'certitude' && <span className="ml-1 align-middle normal-case"><InfoBulle texte={`${AIDE_CERTITUDE} Libellés : « probable » ≥ ${SEUILS_LIBELLE.probable * 100} %, « possible » ≥ ${SEUILS_LIBELLE.possible * 100} %, sinon « à confirmer ».`} libelle="Comment lire la certitude" /></span>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {lignes.length === 0 && <tr><td colSpan={5} className="px-3 py-8 text-center text-encre-doux">Aucune clause ne correspond aux filtres.</td></tr>}
            {lignes.map((c) => {
              const f = FAMILLE[c.famille]
              return (
                <tr key={c.resultat_id} className="border-t border-trait align-top hover:bg-parchemin/60">
                  <td className="whitespace-nowrap px-3 py-3"><span className="inline-flex items-center gap-2 font-medium" style={{ color: f.couleur }}><Pastille famille={c.famille} />{f.nom}</span></td>
                  <td className="px-3 py-3"><button type="button" onClick={() => voir(c.page, c.segment_id)} className="rounded border border-trait px-2 py-0.5 text-[12px] tabular-nums hover:border-or hover:text-or-600" title="Ouvrir dans le document">p. {c.page}</button></td>
                  <td className="max-w-xl px-3 py-3">
                    {c.section && <p className="text-[11px] font-semibold uppercase tracking-wide text-encre-doux">{c.section}</p>}
                    <p className="text-[12px] leading-snug">{extrait(c.citation, 220)}</p>
                  </td>
                  <td className="w-56 px-3 py-3"><Certitude valeur={c.certitude} couleur={f.couleur} /><p className="mt-1 text-[11px] text-encre-pale">score brut {c.score}</p></td>
                  <td className="px-3 py-3"><Revue contratId={contrat.id} cible="clause" cle={c.resultat_id} revues={revues} onChange={rechargerRevues} compact /></td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className="text-[12px] text-encre-pale">{lignes.length} clause(s) affichée(s) sur {clauses.length}. Cliquer sur une page ouvre le passage dans le document.</p>
    </div>
  )
}
