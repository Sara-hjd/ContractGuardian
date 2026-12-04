// Synthèse d'un contrat : indicateurs clés, clauses par famille (graphique), points d'attention, revue, exports.
import { useEffect, useState } from 'react'
import { AlertTriangle, CheckCircle2, Download, FileWarning, ListChecks, MessagesSquare, TriangleAlert } from 'lucide-react'
import { API, appeler } from '../lib/api'
import { FAMILLES } from '../lib/familles'
import { BadgeExperimental, Carte, Erreur, InfoBulle, Squelette, TitreSection } from '../components/ui'

function Indicateur({ icone: Icone, valeur, libelle, detail, chargement }) {
  return (
    <Carte className="p-4">
      <div className="flex items-center gap-2 text-[12px] text-encre-doux"><Icone size={14} className="text-or" aria-hidden />{libelle}</div>
      {chargement ? <div className="squelette mt-2 h-8 w-16" /> : <p className="mt-1 font-titre text-[30px] font-semibold leading-none text-nuit tabular-nums">{valeur}</p>}
      {detail && <p className="mt-1.5 text-[12px] text-encre-pale">{detail}</p>}
    </Carte>
  )
}

// Barres horizontales, une par famille (identité = couleur fixe + nom), étiquette directe, info-bulle au survol.
function GraphiqueFamilles({ comptes, onChoisir }) {
  const [survol, setSurvol] = useState(null)
  const max = Math.max(1, ...FAMILLES.map((f) => comptes[f.cle] || 0))
  return (
    <div>
      <ul className="space-y-3" aria-label="Clauses détectées par famille">
        {FAMILLES.map((f) => {
          const n = comptes[f.cle] || 0
          return (
            <li key={f.cle} className="relative">
              <button type="button" onClick={() => onChoisir(f.cle)} onMouseEnter={() => setSurvol(f.cle)} onMouseLeave={() => setSurvol(null)}
                onFocus={() => setSurvol(f.cle)} onBlur={() => setSurvol(null)} className="grid w-full grid-cols-[120px_1fr_34px] items-center gap-3 rounded py-1 text-left hover:bg-parchemin">
                <span className="flex items-center gap-2 text-[13px] text-encre"><f.icone size={14} style={{ color: f.couleur }} aria-hidden />{f.nom}</span>
                <span className="h-3 overflow-hidden rounded-r bg-parchemin-200">
                  <span className="block h-full rounded-r transition-[width] duration-500" style={{ width: `${(n / max) * 100}%`, background: f.couleur, opacity: survol && survol !== f.cle ? 0.45 : 1 }} />
                </span>
                <span className="text-right text-[13px] font-semibold tabular-nums text-encre">{n}</span>
              </button>
              {survol === f.cle && (
                <span role="tooltip" className="absolute left-[132px] top-full z-20 mt-1 rounded border border-trait bg-white px-3 py-2 text-[12px] shadow-lg">
                  <strong className="text-nuit">{f.nom}</strong> : {n} clause{n > 1 ? 's' : ''} détectée{n > 1 ? 's' : ''} — cliquer pour les voir
                </span>
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

export default function Synthese({ contrat, voir, allerA }) {
  const [donnees, setDonnees] = useState(null)
  const [alertes, setAlertes] = useState(null)
  const [erreur, setErreur] = useState('')
  useEffect(() => {
    Promise.all([appeler(`/contrats/${contrat.id}/clauses`), appeler(`/contrats/${contrat.id}/pages`),
      appeler(`/contrats/${contrat.id}/revues`), appeler(`/contrats/${contrat.id}/executions`)])
      .then(([c, p, r, e]) => setDonnees({ clauses: c.clauses, pages: p.pages, revues: r.revues, executions: e.executions }))
      .catch((err) => setErreur(err.message))
    appeler(`/contrats/${contrat.id}/alertes`).then((a) => setAlertes(a.alertes)).catch(() => setAlertes([]))
  }, [contrat.id])

  if (erreur) return <Erreur>Impossible de charger la synthèse : {erreur}</Erreur>
  const comptes = {}
  donnees?.clauses.forEach((c) => { comptes[c.famille] = (comptes[c.famille] || 0) + 1 })
  const sansTexte = donnees?.pages.filter((p) => p.statut_extraction === 'sans_texte') || []
  const peuTexte = donnees?.pages.filter((p) => p.statut_extraction === 'peu_de_texte') || []
  const revuesClauses = Object.entries(donnees?.revues || {}).filter(([k]) => k.startsWith('clause:'))
  const verifiees = revuesClauses.filter(([, v]) => v.statut !== 'a_verifier').length
  const questions = donnees?.executions.filter((e) => e.type !== 'alertes').length ?? 0
  const total = donnees?.clauses.length ?? 0

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Indicateur icone={ListChecks} libelle="Clauses détectées" valeur={total} chargement={!donnees} detail={`${Object.keys(comptes).length} familles sur 4`} />
        <Indicateur icone={FileWarning} libelle="Pages lues" valeur={donnees ? `${donnees.pages.length - sansTexte.length}/${donnees.pages.length}` : ''} chargement={!donnees}
          detail={sansTexte.length ? `${sansTexte.length} page(s) sans texte (scan)` : 'toutes les pages ont du texte'} />
        <Indicateur icone={TriangleAlert} libelle="Points à vérifier (alertes)" valeur={alertes?.length ?? ''} chargement={alertes == null} detail="fonctionnalité expérimentale" />
        <Indicateur icone={MessagesSquare} libelle="Questions posées" valeur={questions} chargement={!donnees} detail="chacune avec sa trace" />
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.3fr_1fr]">
        <Carte className="p-5">
          <TitreSection icone={ListChecks} droite={<InfoBulle texte="Nombre de passages détectés par famille. Cliquer sur une famille ouvre la liste filtrée des clauses." />}>
            Clauses par famille
          </TitreSection>
          {donnees ? <GraphiqueFamilles comptes={comptes} onChoisir={(f) => allerA('clauses', { famille: f })} /> : <Squelette lignes={4} />}
          {donnees && (
            <table className="sr-only"><caption>Clauses par famille</caption><tbody>
              {FAMILLES.map((f) => <tr key={f.cle}><th>{f.nom}</th><td>{comptes[f.cle] || 0}</td></tr>)}
            </tbody></table>
          )}
        </Carte>

        <Carte className="p-5">
          <TitreSection icone={AlertTriangle}>Points d’attention</TitreSection>
          {!donnees ? <Squelette lignes={4} /> : (
            <ul className="space-y-3 text-[13px]">
              <li className="flex gap-2">
                <TriangleAlert size={15} className="mt-0.5 shrink-0 text-or" aria-hidden />
                <span>{alertes == null ? 'Analyse des paires de clauses…' : <>{alertes.length} point(s) à vérifier entre clauses <BadgeExperimental /></>}
                  {alertes?.length > 0 && <button type="button" className="ml-2 text-or-600 underline" onClick={() => allerA('alertes')}>voir</button>}</span>
              </li>
              <li className="flex gap-2">
                <FileWarning size={15} className={`mt-0.5 shrink-0 ${sansTexte.length ? 'text-resiliation' : 'text-confidentialite'}`} aria-hidden />
                <span>{sansTexte.length ? <>Pages sans texte, non analysées : {sansTexte.map((p) => p.numero).join(', ')}</> : 'Aucune page scannée : tout le texte a été lu.'}
                  {peuTexte.length > 0 && <span className="text-encre-pale"> · peu de texte : p. {peuTexte.map((p) => p.numero).join(', ')}</span>}</span>
              </li>
              <li className="flex gap-2">
                <CheckCircle2 size={15} className="mt-0.5 shrink-0 text-confidentialite" aria-hidden />
                <span>Revue humaine : {verifiees} clause(s) tranchée(s) sur {total}
                  <span className="mt-1.5 block h-1.5 w-48 overflow-hidden rounded-full bg-parchemin-200"><span className="block h-full bg-confidentialite" style={{ width: `${total ? (verifiees / total) * 100 : 0}%` }} /></span></span>
              </li>
            </ul>
          )}
          <div className="mt-5 border-t border-trait pt-4">
            <p className="mb-2 text-[12px] font-semibold text-encre-doux">Exporter le rapport (clauses, alertes, questions, revues, versions des modèles, limites)</p>
            <div className="flex gap-2">
              <a className="bouton-principal" href={`${API}/contrats/${contrat.id}/rapport.pdf`}><Download size={14} aria-hidden /> PDF</a>
              <a className="bouton" href={`${API}/contrats/${contrat.id}/rapport.json`}><Download size={14} aria-hidden /> JSON</a>
            </div>
          </div>
        </Carte>
      </div>
      {donnees && total > 0 && (
        <p className="text-[12px] text-encre-pale">Astuce : ouvrez l’onglet <button type="button" className="underline" onClick={() => voir(donnees.clauses[0].page, donnees.clauses[0].segment_id)}>Document</button> pour voir les clauses surlignées dans le PDF.</p>
      )}
    </div>
  )
}
